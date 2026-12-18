"""Adapters for trusted external sources. Real data only, attribution kept.
Keys come from .env. Without a key an adapter reports unavailable; it never
fakes data. Every adapter raises on an outage and the caller falls back."""
import asyncio
import re
import xml.etree.ElementTree as ET

from .config import settings
from .core import http
from .core.cache import TTLCache
from .rag.text import normalize, shorten, split_sentences

_cache = TTLCache(maxsize=2000)


async def _fetch(url: str, params: dict | None, cache_key: str, parse, ttl: float | None = None):
    if not settings.external_lookups:
        raise http.ExternalServiceError("external lookups are switched off")

    async def load():
        r = await http.request("GET", url, params=params)
        return None if r.status_code == 404 else parse(http.ensure_ok(r))

    if not cache_key:
        return await load()
    return await _cache.get_or_load(cache_key, ttl or settings.external_cache_seconds, load)


async def _get_json(url: str, params: dict | None = None, cache_key: str = "", ttl: float | None = None):
    return await _fetch(url, params, cache_key, lambda r: r.json(), ttl)


async def _get_text(url: str, params: dict | None = None, cache_key: str = ""):
    return await _fetch(url, params, cache_key, lambda r: r.text)


def _clean(text: str, limit: int = 600) -> str:
    text = re.sub(r"</(p|li|h\d|ul)>", ". ", text or "")  # keep list items apart
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).strip()
    text = re.sub(r"\s+([.,;:?!])", r"\1", text)
    text = re.sub(r"([.?!:;,])(\s*\.)+", r"\1", text)
    return shorten(text, limit)


# --- MedlinePlus (NLM public web service, no key; returns XML) ---
MEDLINE_SOURCE = "MedlinePlus (U.S. National Library of Medicine)"


def parse_medlineplus_xml(xml_text: str, limit: int = 600) -> list[dict]:
    if "<!ENTITY" in xml_text:  # refuse entity-expansion tricks
        return []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return []
    out = []
    for doc in root.iter("document"):
        fields, aliases = {}, []
        for c in doc.findall("content"):
            if c.get("name") == "altTitle":
                aliases.append(_clean(c.text or "", 160))
            fields.setdefault(c.get("name"), c.text or "")
        title = _clean(fields.get("title", ""), 160)
        if title:
            out.append({"title": title, "aliases": aliases,
                        "summary": _clean(fields.get("FullSummary") or fields.get("snippet", ""), limit),
                        "url": doc.get("url", ""), "source": MEDLINE_SOURCE})
    return out


def parse_medlineplus(data) -> list[dict]:
    if isinstance(data, str):
        return parse_medlineplus_xml(data)
    out = []
    for doc in (data or {}).get("nlmSearchResult", {}).get("list", {}).get("document", []):
        fields = {c.get("name"): c.get("content", "") for c in doc.get("content", [])}
        out.append({"title": _clean(fields.get("title", ""), 160),
                    "summary": _clean(fields.get("FullSummary") or fields.get("snippet", "")),
                    "url": doc.get("url", ""), "source": MEDLINE_SOURCE})
    return [o for o in out if o["title"]]


async def medlineplus_search(term: str) -> list[dict]:
    text = await _get_text("https://wsearch.nlm.nih.gov/ws/query",
                           {"db": "healthTopics", "term": term, "retmax": 5},
                           cache_key=f"medline:{term.lower()}")
    return parse_medlineplus_xml(text or "", limit=8000)


# --- openFDA drug labels (public, key optional for higher limits) ---
_INTERACTION_SECTIONS = ("drug_interactions", "ask_doctor_or_pharmacist", "ask_doctor", "do_not_use",
                         "contraindications", "boxed_warning", "warnings", "warnings_and_cautions")


def _best_label(results: list[dict], name: str) -> dict | None:
    """Prefer the single-ingredient label over combination products."""
    def generic(r):
        return " ".join(r.get("openfda", {}).get("generic_name") or [])
    matching = [r for r in results if normalize(name) in normalize(generic(r))] if name else results
    return min(matching, key=lambda r: len(generic(r)), default=None)


def parse_openfda(data: dict, name: str = "") -> dict | None:
    label = _best_label((data or {}).get("results") or [], name)
    if not label:
        return None
    openfda = label.get("openfda", {})

    def section(*keys, limit=600):
        text = next((" ".join(label[k]) for k in keys if label.get(k)), "")
        text = re.sub(r"^\s*(\d+(\.\d+)*\s+)?(INDICATIONS (AND|&) USAGE|PURPOSES?|USES?|"
                      r"WARNINGS?( AND PRECAUTIONS)?|DRUG INTERACTIONS|Purposes?|Uses?|Warnings?)\b[:\s]*",
                      "", text)
        return _clean(text, limit)

    set_id = label.get("set_id") or (openfda.get("spl_set_id") or [""])[0]
    return {"name": ((openfda.get("generic_name") or openfda.get("brand_name") or [""])[0]).title(),
            "purpose": section("indications_and_usage", "purpose"),
            "warnings": section("boxed_warning", "warnings", "warnings_and_cautions"),
            "interaction_text": " ".join(section(k, limit=30000) for k in _INTERACTION_SECTIONS
                                         if label.get(k)),
            "source": "openFDA (U.S. Food and Drug Administration)",
            "url": f"https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid={set_id}" if set_id
                   else "https://open.fda.gov/apis/drug/label/"}


async def openfda_drug(name: str) -> dict | None:
    name = " ".join(re.sub(r"[^\w\s-]", " ", name).split())  # no query syntax from user text
    if not name:
        return None
    params = {"search": f'openfda.generic_name:"{name}"', "limit": 15}
    if settings.openfda_api_key:
        params["api_key"] = settings.openfda_api_key
    data = await _get_json("https://api.fda.gov/drug/label.json", params,
                           cache_key=f"fda:{name.lower()}")
    return parse_openfda(data or {}, name)


async def label_interaction(first: str, second: str) -> dict:
    """What each medicine's official label says about the other one."""
    from .wellbeing.medicines import CLASSES, canonical, fda_name
    a, b = canonical(first), canonical(second)
    labels = await asyncio.gather(openfda_drug(fda_name(a)), openfda_drug(fda_name(b)),
                                  return_exceptions=True)
    if any(isinstance(x, Exception) for x in labels):
        # With half the evidence, "nothing found" would be misleading.
        raise http.ExternalServiceError("drug label search is unavailable")
    findings = []
    for label, other in ((labels[0], b), (labels[1], a)):
        if not label:
            continue
        for words in ((other, fda_name(other)), CLASSES.get(other, ())):  # exact name first
            pattern = "|".join(rf"\b{re.escape(w)}" for w in dict.fromkeys(words))
            hit = pattern and next((s for s in split_sentences(label.get("interaction_text", ""))
                                    if re.search(pattern, s, re.I)), None)
            if hit:
                findings.append({"label": label["name"], "about": other, "text": shorten(hit, 260),
                                 "source": label["source"], "url": label["url"]})
                break
    return {"medicines": [a, b], "labels_found": [bool(x) for x in labels], "findings": findings}


# --- NCBI E-utilities / PubMed (public, key optional) ---
def parse_pubmed(esearch: dict, esummary: dict) -> list[dict]:
    result = (esummary or {}).get("result", {})
    out = []
    for uid in result.get("uids", []):
        item = result.get(uid, {})
        out.append({"title": _clean(item.get("title", ""), 220),
                    "journal": item.get("fulljournalname", ""), "date": item.get("pubdate", ""),
                    "url": f"https://pubmed.ncbi.nlm.nih.gov/{uid}/", "source": "PubMed (NCBI)"})
    return [o for o in out if o["title"]]


async def pubmed_search(term: str) -> list[dict]:
    base = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    key = {"api_key": settings.ncbi_api_key} if settings.ncbi_api_key else {}
    found = await _get_json(f"{base}/esearch.fcgi", {"db": "pubmed", "term": term, "retmode": "json",
                            "retmax": 5, "sort": "relevance", **key}, cache_key=f"pm:{term.lower()}")
    ids = ",".join((found or {}).get("esearchresult", {}).get("idlist", []))
    if not ids:
        return []
    summary = await _get_json(f"{base}/esummary.fcgi", {"db": "pubmed", "id": ids, "retmode": "json", **key},
                              cache_key=f"pmsum:{ids}")
    return parse_pubmed(found, summary or {})


# --- USDA FoodData Central (key required) ---
_NUTRIENTS = ("Energy", "Protein", "Carbohydrate, by difference", "Total lipid (fat)",
              "Fiber, total dietary", "Sodium, Na")


def parse_usda(data: dict) -> list[dict]:
    out = []
    for food in (data or {}).get("foods", [])[:50]:
        nutrients = {}
        for n in food.get("foodNutrients", []):
            if n.get("nutrientName") in _NUTRIENTS and str(n.get("unitName", "")).lower() != "kj":
                nutrients.setdefault(n["nutrientName"], f"{n.get('value')} {n.get('unitName', '')}")
        out.append({"name": food.get("description", "").title(), "nutrients": nutrients,
                    "source": "USDA FoodData Central",
                    "url": f"https://fdc.nal.usda.gov/food-details/{food.get('fdcId')}/nutrients"})
    return out


async def usda_food(term: str) -> list[dict]:
    if not settings.usda_api_key:
        return []  # honest: needs USDA_API_KEY in .env
    # Reference foods (values per 100 g) rather than branded packets.
    data = await _get_json("https://api.nal.usda.gov/fdc/v1/foods/search",
                           {"query": term, "pageSize": 50, "dataType": "Foundation,SR Legacy",
                            "api_key": settings.usda_api_key}, cache_key=f"usda:{term.lower()}")
    return parse_usda(data or {})


# --- Google Maps Places (key required, OpenStreetMap fallback in geo.py) ---
def parse_google_places(data: dict, lat: float, lon: float) -> list[dict]:
    from .geo import distance_km
    out = []
    for p in (data or {}).get("results", [])[:8]:
        loc = p.get("geometry", {}).get("location", {})
        if "lat" not in loc:
            continue
        point = f"{loc['lat']},{loc['lng']}"
        out.append({"name": p.get("name", ""), "kind": "", "lat": loc["lat"], "lon": loc["lng"],
                    "address": p.get("vicinity", ""),
                    "distance_km": distance_km(lat, lon, loc["lat"], loc["lng"]),
                    "phone": "", "opening_hours": "",
                    "directions_url": f"https://www.google.com/maps/dir/?api=1&destination={point}",
                    "map_url": f"https://www.google.com/maps/search/?api=1&query={point}"})
    return sorted(out, key=lambda x: x["distance_km"])


async def google_nearby(kind: str, lat: float, lon: float) -> list[dict]:
    if not settings.google_maps_api_key:
        return []
    types = {"pharmacy": "pharmacy", "hospital": "hospital", "clinic": "doctor"}
    data = await _get_json("https://maps.googleapis.com/maps/api/place/nearbysearch/json",
                           {"location": f"{lat},{lon}", "radius": 5000, "type": types[kind],
                            "key": settings.google_maps_api_key})
    return parse_google_places(data or {}, lat, lon)


# --- RxNav (U.S. National Library of Medicine, free, no key): medicine names and ingredients ---
RXNAV = "https://rxnav.nlm.nih.gov/REST"
RXNAV_SOURCE = "RxNorm (U.S. National Library of Medicine)"


def parse_rxnav_candidates(data: dict, least: float = 6.0) -> list[dict]:
    """RxNorm names that match well enough; weak guesses are dropped."""
    out = {}
    for c in (data or {}).get("approximateGroup", {}).get("candidate", []) or []:
        name = (c.get("name") or "").strip()
        if c.get("source") == "RXNORM" and name and float(c.get("score") or 0) >= least and len(name) <= 80:
            out.setdefault(name.lower(), {"name": name, "rxcui": c.get("rxcui", "")})
    return list(out.values())


def parse_rxnav_ingredients(data: dict) -> list[str]:
    groups = (data or {}).get("allRelatedGroup", {}).get("conceptGroup", []) or []
    return sorted({p["name"].lower() for g in groups if g.get("tty") == "IN"
                   for p in g.get("conceptProperties", []) or [] if p.get("name")})


async def rxnav_match(name: str) -> list[dict]:
    term = " ".join(re.sub(r"[^\w\s-]", " ", name).split())[:60]
    if len(term) < 3:
        return []
    data = await _get_json(f"{RXNAV}/approximateTerm.json", {"term": term, "maxEntries": 8},
                           cache_key=f"rxa:{term.lower()}")
    return parse_rxnav_candidates(data or {})


async def rxnav_ingredients(rxcui: str) -> list[str]:
    if not re.fullmatch(r"\d{1,9}", rxcui or ""):
        return []
    data = await _get_json(f"{RXNAV}/rxcui/{rxcui}/allrelated.json", cache_key=f"rxi:{rxcui}")
    return parse_rxnav_ingredients(data or {})


# --- Open-Meteo (free, no key, CC BY 4.0): air, heat and sun for today ---
METEO_SOURCE = "Open-Meteo.com (CC BY 4.0), CAMS air quality"
# Forecasts are refreshed every 15 minutes and air every hour at the source.
WEATHER_TTL, AIR_TTL = 15 * 60, 30 * 60
FORECAST = "https://api.open-meteo.com/v1/forecast"
AIR_QUALITY = "https://air-quality-api.open-meteo.com/v1/air-quality"
_last_good = TTLCache(maxsize=500)
POLLEN = ("grass_pollen", "birch_pollen", "alder_pollen", "olive_pollen", "mugwort_pollen", "ragweed_pollen")


async def environment_today(lat: float, lon: float) -> dict:
    """Only a rounded place (about 10 km) is sent, never the exact position."""
    lat, lon = round(lat, 1), round(lon, 1)
    where = {"latitude": lat, "longitude": lon, "timezone": "auto", "forecast_days": 1}
    air, weather = await asyncio.gather(
        _get_json("https://air-quality-api.open-meteo.com/v1/air-quality",
                  {**where, "current": "us_aqi,pm2_5", "hourly": "us_aqi"}, cache_key=f"air:{lat}:{lon}", ttl=AIR_TTL),
        _get_json("https://api.open-meteo.com/v1/forecast",
                  {**where, "current": "temperature_2m,apparent_temperature,relative_humidity_2m",
                   "daily": "apparent_temperature_max,apparent_temperature_min,uv_index_max"},
                  cache_key=f"wx:{lat}:{lon}", ttl=WEATHER_TTL))
    hourly = [v for v in (air or {}).get("hourly", {}).get("us_aqi", []) if v is not None]
    current, daily = (weather or {}).get("current", {}), (weather or {}).get("daily", {})
    first = lambda key: (daily.get(key) or [None])[0]
    return {"aqi": (air or {}).get("current", {}).get("us_aqi"), "aqi_max": max(hourly) if hourly else None,
            "pm2_5": (air or {}).get("current", {}).get("pm2_5"), "temperature": current.get("temperature_2m"),
            "feels_like": current.get("apparent_temperature"), "humidity": current.get("relative_humidity_2m"),
            "feels_max": first("apparent_temperature_max"), "feels_min": first("apparent_temperature_min"),
            "uv_max": first("uv_index_max"), "source": METEO_SOURCE, "url": "https://open-meteo.com/"}


def integration_status() -> dict:
    return {"medlineplus": "connected (public, no key)",
            "openfda": "connected (public" + (", key set)" if settings.openfda_api_key else ", no key)"),
            "ncbi_pubmed": "connected (public" + (", key set)" if settings.ncbi_api_key else ", no key)"),
            "usda_fooddata": "connected" if settings.usda_api_key else "needs USDA_API_KEY",
            "google_maps": "connected" if settings.google_maps_api_key
                           else "needs GOOGLE_MAPS_API_KEY (OpenStreetMap fallback active)",
            "rxnorm": "connected (public, no key)", "open_meteo": "connected (public, no key)",
            "who_library": "local approved books",
            "email": "connected" if settings.smtp_host and settings.smtp_from
                     else "needs SMTP_HOST and SMTP_FROM (password reset emails cannot be sent)"}


async def weather_week(lat: float, lon: float) -> dict:
    """Now, the next 48 hours and 7 days, with air quality for 5 days.
    Only a rounded place (about 1 km) is sent, never the exact position."""
    lat, lon = round(lat, 2), round(lon, 2)
    where = {"latitude": lat, "longitude": lon, "timezone": "auto"}
    weather, air = await asyncio.gather(
        _get_json(FORECAST, {**where, "forecast_days": 7,
                  "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m,"
                             "wind_gusts_10m,precipitation,is_day,uv_index",
                  "hourly": "temperature_2m,apparent_temperature,precipitation_probability,weather_code,uv_index,is_day",
                  "daily": "weather_code,temperature_2m_max,temperature_2m_min,apparent_temperature_max,"
                           "apparent_temperature_min,precipitation_sum,precipitation_probability_max,uv_index_max,"
                           "sunrise,sunset,wind_speed_10m_max"},
                  cache_key=f"week:{lat}:{lon}", ttl=WEATHER_TTL),
        _get_json(AIR_QUALITY, {**where, "forecast_days": 5, "current": "us_aqi,pm2_5,pm10,ozone,nitrogen_dioxide",
                                "hourly": "us_aqi," + ",".join(POLLEN)},
                  cache_key=f"airweek:{lat}:{lon}", ttl=AIR_TTL),
        return_exceptions=True)
    key = f"{lat}:{lon}"
    if isinstance(weather, BaseException) or not weather:
        # A short outage at the source: show the last good forecast, marked as older.
        old = _last_good.get(key)
        if old:
            return {**old, "stale": True}
        raise http.ExternalServiceError("weather is not available")
    fresh = {"weather": weather, "air": None if isinstance(air, BaseException) else air,
             "source": METEO_SOURCE, "url": "https://open-meteo.com/"}
    if fresh["air"] is None and (_last_good.get(key) or {}).get("air"):
        fresh["air"] = _last_good.get(key)["air"]
    _last_good.set(key, fresh, 3 * 3600)
    return fresh


async def find_places(name: str) -> list[dict]:
    """Towns and cities by name, for people who do not share their location."""
    data = await _get_json("https://geocoding-api.open-meteo.com/v1/search",
                           {"name": name, "count": 6, "language": "en", "format": "json"},
                           cache_key=f"geo:{normalize(name)}", ttl=24 * 3600)
    return [{"name": r["name"], "area": ", ".join(x for x in (r.get("admin1"), r.get("country")) if x),
             "lat": round(r["latitude"], 2), "lon": round(r["longitude"], 2)}
            for r in (data or {}).get("results", []) if "latitude" in r]
