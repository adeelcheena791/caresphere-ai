"""Nearby healthcare places. Real places only: never invented names or distances."""
import asyncio
import math
import time

from . import integrations
from .core import http
from .core.cache import TTLCache

NOMINATIM = "https://nominatim.openstreetmap.org/search"
OVERPASS = "https://overpass-api.de/api/interpreter"
OVERPASS_BACKUP = "https://overpass.private.coffee/api/interpreter"
NEAR, WIDE = 0.055, (0.25, 0.7)  # degrees each way: about 6 km, then 25 and 70 km
MOST, ENOUGH = 20, 3  # with fewer than ENOUGH places, the next service is asked too
TYPES = {"pharmacy": {"pharmacy", "chemist"}, "hospital": {"hospital"}, "clinic": {"clinic", "doctors"}}
KINDS = ("pharmacy", "hospital", "clinic")
_places = TTLCache(maxsize=500)
_next_search = 0.0


def distance_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * 6371.0 * math.asin(math.sqrt(a)), 2)


def _place(kind, name, lat, lon, origin, address="", tags=None):
    tags = tags or {}
    return {"name": name, "kind": kind, "lat": lat, "lon": lon, "address": address,
            "distance_km": distance_km(*origin, lat, lon),
            "phone": tags.get("phone") or tags.get("contact:phone") or "",
            "opening_hours": tags.get("opening_hours") or "",
            "directions_url": f"https://www.google.com/maps/dir/?api=1&destination={lat},{lon}",
            "map_url": f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=16/{lat}/{lon}"}


async def _search(params: dict) -> list[dict]:
    """The free service allows one search per second, so searches wait their turn."""
    global _next_search
    now = time.monotonic()
    start = max(now, _next_search)
    if start - now > 8:
        raise http.ExternalServiceError("map search is busy")
    _next_search = start + 1.1
    await asyncio.sleep(start - now)
    return http.ensure_ok(await http.request("GET", NOMINATIM, params={"format": "json", **params})).json()


async def _geocode(city: str):
    async def load():
        hits = await _search({"q": city, "limit": 1})
        return (float(hits[0]["lat"]), float(hits[0]["lon"])) if hits else None
    return await _places.get_or_load(f"city:{city.strip().lower()}", 86400, load)


async def _nominatim(kind, lat, lon, d=NEAR):
    hits = await _search({"q": kind, "limit": 40, "bounded": 1, "extratags": 1,
                          "viewbox": f"{lon - d},{lat + d},{lon + d},{lat - d}"})
    return [_place(kind, h.get("name") or h.get("display_name", "").split(",")[0],
                   float(h["lat"]), float(h["lon"]), (lat, lon), h.get("display_name", ""),
                   h.get("extratags"))
            for h in hits if h.get("type") in TYPES[kind]]


async def _nominatim_wide(kind, lat, lon):
    """Small towns and villages: look further until something is found."""
    for d in WIDE:
        places = await _nominatim(kind, lat, lon, d)
        if places:
            return places
    return []


async def _overpass(kind, lat, lon, url=OVERPASS):
    area = f'["amenity"="{kind}"](around:8000,{lat},{lon});'
    r = http.ensure_ok(await http.request("POST", url, retries=0, timeout=7, data={
        "data": f"[out:json][timeout:6];(node{area}way{area});out center 40;"}))
    out = []
    for e in r.json().get("elements", []):
        tags, point = e.get("tags", {}), e if "lat" in e else e.get("center", {})
        if "lat" in point:
            out.append(_place(kind, tags.get("name") or f"{kind.title()} (name not listed)",
                              point["lat"], point["lon"], (lat, lon), "", tags))
    return out


async def _overpass_backup(kind, lat, lon):
    return await _overpass(kind, lat, lon, OVERPASS_BACKUP)


async def nearby_places(kind: str, lat=None, lon=None, city: str = "") -> dict:
    """Google Maps when a key is set, then OpenStreetMap (two services)."""
    if (lat is None or lon is None) and city.strip():
        found = await _geocode(city)
        if not found:
            return {"places": [], "center": None, "city_not_found": True,
                    "note": f"I could not find the location '{city}'."}
        lat, lon = found
    if lat is None or lon is None:
        return {"places": [], "center": None, "needs_location": True}

    async def load():
        found, used, failed = [], "", 0

        async def ask(*services):
            """Services in one group are asked at the same time."""
            nonlocal found, used, failed
            answers = await asyncio.gather(*(search(kind, lat, lon) for _, search in services), return_exceptions=True)
            for (source, _), places in zip(services, answers):
                if isinstance(places, BaseException):
                    failed += 1
                elif places:
                    found, used = [*found, *places], used or source

        await ask(("Google Maps", integrations.google_nearby))
        if len(found) < ENOUGH:
            await ask(("OpenStreetMap", _nominatim))
        if len(found) < ENOUGH:
            await ask(("OpenStreetMap", _overpass), ("OpenStreetMap", _overpass_backup), ("OpenStreetMap", _nominatim_wide))
        if not found and failed >= 4:  # the map services failed: an error, not "nothing nearby"
            raise http.ExternalServiceError("map search is unavailable")
        unique = {(p["name"], round(p["lat"], 3), round(p["lon"], 3)): {**p, "kind": kind} for p in found}
        return {"places": sorted(unique.values(), key=lambda p: p["distance_km"])[:MOST],
                "center": {"lat": lat, "lon": lon}, "source": used or "OpenStreetMap"}

    # Rounded to about 10 m, so asking again from the same spot is instant.
    return await _places.get_or_load(f"{kind}:{lat:.4f}:{lon:.4f}", 900, load)
