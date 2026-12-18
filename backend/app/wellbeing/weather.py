"""The week's weather turned into plain health guidance.

Sources of the rules: US EPA air quality bands, WHO heat, cold, UV and
mosquito (dengue) advice. General public-health guidance only; no diagnosis.
The raw numbers come from Open-Meteo and are never invented here."""
from . import environment

# WMO weather codes: (words, day picture, night picture)
CODES = {
    0: ("Clear sky", "☀️", "🌙"), 1: ("Mostly clear", "🌤️", "🌙"), 2: ("Partly cloudy", "⛅", "☁️"),
    3: ("Cloudy", "☁️", "☁️"), 45: ("Fog", "🌫️", "🌫️"), 48: ("Freezing fog", "🌫️", "🌫️"),
    51: ("Light drizzle", "🌦️", "🌧️"), 53: ("Drizzle", "🌦️", "🌧️"), 55: ("Heavy drizzle", "🌧️", "🌧️"),
    56: ("Freezing drizzle", "🌧️", "🌧️"), 57: ("Freezing drizzle", "🌧️", "🌧️"),
    61: ("Light rain", "🌦️", "🌧️"), 63: ("Rain", "🌧️", "🌧️"), 65: ("Heavy rain", "🌧️", "🌧️"),
    66: ("Freezing rain", "🌧️", "🌧️"), 67: ("Freezing rain", "🌧️", "🌧️"),
    71: ("Light snow", "🌨️", "🌨️"), 73: ("Snow", "🌨️", "🌨️"), 75: ("Heavy snow", "❄️", "❄️"), 77: ("Snow grains", "🌨️", "🌨️"),
    80: ("Rain showers", "🌦️", "🌧️"), 81: ("Rain showers", "🌧️", "🌧️"), 82: ("Violent rain showers", "⛈️", "⛈️"),
    85: ("Snow showers", "🌨️", "🌨️"), 86: ("Heavy snow showers", "❄️", "❄️"),
    95: ("Thunderstorm", "⛈️", "⛈️"), 96: ("Thunderstorm with hail", "⛈️", "⛈️"), 99: ("Thunderstorm with hail", "⛈️", "⛈️"),
}
POLLEN_HIGH = {"grass_pollen": 50, "birch_pollen": 80, "alder_pollen": 80, "olive_pollen": 50,
               "mugwort_pollen": 50, "ragweed_pollen": 50}  # grains per m³, a common "high" level
POLLEN_NAME = {"grass_pollen": "grass", "birch_pollen": "birch", "alder_pollen": "alder", "olive_pollen": "olive",
               "mugwort_pollen": "mugwort", "ragweed_pollen": "ragweed"}


def describe(code, day=1) -> tuple[str, str]:
    words, sun, moon = CODES.get(code, ("", "🌡️", "🌡️"))
    return words, sun if day else moon


def _r(v, digits=0):
    return None if v is None else (round(v) if digits == 0 else round(v, digits))


def _col(block: dict, key: str, n: int) -> list:
    values = (block or {}).get(key) or []
    return list(values) + [None] * (n - len(values))


def _hours(weather: dict, air: dict | None) -> list[dict]:
    h = weather.get("hourly") or {}
    times = h.get("time") or []
    n = len(times)
    aqi_at = {}
    if air:
        ah = air.get("hourly") or {}
        aqi_at = dict(zip(ah.get("time") or [], ah.get("us_aqi") or []))
    cols = {k: _col(h, k, n) for k in ("temperature_2m", "apparent_temperature", "precipitation_probability",
                                        "weather_code", "uv_index", "is_day")}
    out = []
    for i, t in enumerate(times):
        words, icon = describe(cols["weather_code"][i], cols["is_day"][i] if cols["is_day"][i] is not None else 1)
        out.append({"time": t, "temp": cols["temperature_2m"][i], "feels": cols["apparent_temperature"][i],
                    "rain": cols["precipitation_probability"][i], "code": cols["weather_code"][i], "words": words,
                    "icon": icon, "uv": cols["uv_index"][i], "day": cols["is_day"][i], "aqi": aqi_at.get(t)})
    return out


def _penalty(h: dict) -> float:
    """How unpleasant or unhealthy an hour outside is. 0 is ideal."""
    feels = h["feels"] if h["feels"] is not None else h["temp"]
    score = 0.0
    if feels is not None:
        score += max(0, feels - 24) * 3 + max(0, 12 - feels) * 2
    score += max(0, (h["uv"] or 0) - 5) * 4
    score += (h["rain"] or 0) * 0.3
    if h["aqi"] is not None:
        score += max(0, h["aqi"] - 50) * 0.15
    return score


def best_time(hours: list[dict], now_index: int) -> dict | None:
    """The best two daylight hours left today (or tomorrow) for a walk or exercise outside."""
    if not hours:
        return None
    today = hours[now_index]["time"][:10]
    for label, day in (("today", today), ("tomorrow", None)):
        if day is None:
            later = [h["time"][:10] for h in hours[now_index:] if h["time"][:10] != today]
            if not later:
                return None
            day = later[0]
        light = [i for i in range(now_index, len(hours)) if hours[i]["time"][:10] == day and hours[i]["day"]]
        pairs = [(i, i + 1) for i in light if i + 1 in light]
        if not pairs:
            continue
        a, b = min(pairs, key=lambda p: _penalty(hours[p[0]]) + _penalty(hours[p[1]]))
        first, second = hours[a], hours[b]
        worst_aqi = max((x for x in (first["aqi"], second["aqi"]) if x is not None), default=None)
        feels = max((x for x in (first["feels"], second["feels"]) if x is not None), default=None)
        indoors = (worst_aqi is not None and worst_aqi > 150) or (feels is not None and (feels >= 38 or feels <= -5))
        if indoors:
            why = "the air is unhealthy" if worst_aqi is not None and worst_aqi > 150 else (
                "it is too hot" if feels >= 38 else "it is too cold")
            note = f"Exercise indoors {label}: even at the best hour {why}."
        else:
            note = "The most comfortable time to walk or exercise outside."
            if worst_aqi is not None and worst_aqi > 100:
                note += " The air is not clean: with asthma, heart or lung disease keep the effort light or stay indoors."
        return {"when": label, "start": first["time"][11:16], "end": f"{(int(second['time'][11:13]) + 1) % 24:02d}:00",
                "feels": _r(feels), "aqi": _r(worst_aqi), "uv": _r(max(first["uv"] or 0, second["uv"] or 0), 1),
                "rain": max(first["rain"] or 0, second["rain"] or 0), "indoors": indoors, "note": note}
    return None


def water_goal(feels_max) -> dict:
    """A simple daily drinking goal for a healthy adult, raised on hot days."""
    litres = 2.0
    if feels_max is not None:
        litres += 1.5 if feels_max >= 40 else 1.0 if feels_max >= 35 else 0.5 if feels_max >= 30 else 0
    return {"litres": litres, "glasses": round(litres * 4),
            "note": "About one glass (250 ml) every waking hour. If a doctor has limited how much you drink "
                    "(for example for heart or kidney disease), follow their advice instead."}


def _days(weather: dict, hours: list[dict]) -> list[dict]:
    d = weather.get("daily") or {}
    times = d.get("time") or []
    n = len(times)
    keys = ("weather_code", "temperature_2m_max", "temperature_2m_min", "apparent_temperature_max",
            "apparent_temperature_min", "precipitation_sum", "precipitation_probability_max", "uv_index_max",
            "sunrise", "sunset", "wind_speed_10m_max")
    c = {k: _col(d, k, n) for k in keys}
    out = []
    for i, day in enumerate(times):
        aqis = [h["aqi"] for h in hours if h["time"][:10] == day and h["aqi"] is not None]
        words, icon = describe(c["weather_code"][i])
        row = {"day": day, "words": words, "icon": icon, "code": c["weather_code"][i],
               "max": _r(c["temperature_2m_max"][i]), "min": _r(c["temperature_2m_min"][i]),
               "feels_max": _r(c["apparent_temperature_max"][i]), "feels_min": _r(c["apparent_temperature_min"][i]),
               "rain_mm": _r(c["precipitation_sum"][i], 1), "rain_chance": c["precipitation_probability_max"][i],
               "uv": _r(c["uv_index_max"][i], 1), "wind": _r(c["wind_speed_10m_max"][i]),
               "sunrise": (c["sunrise"][i] or "")[11:16], "sunset": (c["sunset"][i] or "")[11:16],
               "aqi_max": max(aqis) if aqis else None}
        row["flags"] = _flags(row)
        out.append(row)
    return out


def _flags(day: dict) -> list[dict]:
    flags = []
    fmax, fmin, aqi = day["feels_max"], day["feels_min"], day["aqi_max"]
    if fmax is not None and fmax >= 33:
        flags.append({"level": "bad" if fmax >= 41 else "warn", "text": "Dangerous heat" if fmax >= 41 else "Hot"})
    if fmin is not None and fmin <= 2:
        flags.append({"level": "warn", "text": "Very cold"})
    if aqi is not None and aqi > 100:
        flags.append({"level": "bad" if aqi > 150 else "warn", "text": "Poor air" if aqi > 150 else "Air: sensitive"})
    if day["uv"] is not None and day["uv"] >= 6:
        flags.append({"level": "warn", "text": "Strong sun"})
    if day["code"] is not None and day["code"] >= 95:
        flags.append({"level": "warn", "text": "Storms"})
    elif (day["rain_chance"] or 0) >= 60 or (day["rain_mm"] or 0) >= 5:
        flags.append({"level": "ok", "text": "Rain"})
    return flags


def _extra_cards(days: list[dict], hours: list[dict], now_index: int, air: dict | None,
                 conditions: list[str], has_medicines: bool) -> list[dict]:
    cards = []
    today = days[0] if days else {}
    soon = hours[now_index:now_index + 24]
    if any((h["code"] or 0) >= 95 for h in soon):
        cards.append({"kind": "storm", "level": "warn", "title": "Thunderstorms expected",
                      "text": "Go indoors when you hear thunder and wait 30 minutes after the last one. "
                              "Keep away from open fields, water and tall trees."})
    if today.get("wind") is not None and today["wind"] >= 50:
        cards.append({"kind": "wind", "level": "warn", "title": f"Strong wind (up to {today['wind']} km/h)",
                      "text": "Watch for falling branches and signs. Dust can make asthma worse: keep windows closed."})
    if air:
        ah = air.get("hourly") or {}
        day = today.get("day", "")
        high = []
        for key, limit in POLLEN_HIGH.items():
            vals = [v for t, v in zip(ah.get("time") or [], ah.get(key) or []) if t[:10] == day and v is not None]
            if vals and max(vals) >= limit:
                high.append(POLLEN_NAME[key])
        if high:
            who = "With asthma or hay fever: " if "asthma" in conditions else "If you have hay fever or asthma: "
            cards.append({"kind": "pollen", "level": "bad" if "asthma" in conditions else "warn",
                          "title": f"High pollen ({', '.join(high)})",
                          "text": who + "keep windows closed in the morning, wear sunglasses outside, shower and change "
                                        "clothes after coming in, and take the allergy medicine your doctor advised."})
    warm_wet = [d for d in days[:4] if (d.get("max") or 0) >= 20 and ((d.get("rain_mm") or 0) >= 2 or (d.get("rain_chance") or 0) >= 60)]
    if warm_wet:
        cards.append({"kind": "mosquito", "level": "warn", "title": "Mosquito weather",
                      "text": "Warm, wet days help mosquitoes that spread dengue and malaria. Empty standing water around "
                              "your home every week, use repellent and cover arms and legs. A high fever with body pain "
                              "or any bleeding needs a doctor."})
    if has_medicines and (today.get("feels_max") or 0) >= 35:
        cards.append({"kind": "medicine", "level": "warn", "title": "Keep your medicines cool",
                      "text": "Most medicines must stay below 25 to 30 °C. Keep them out of the sun and never leave them "
                              "in a parked car. Check the label: insulin and some drops need the fridge."})
    return cards


def build(raw: dict, conditions: list[str] | None = None, age: int | None = None, has_medicines: bool = False) -> dict:
    weather, air = raw["weather"], raw.get("air")
    conditions = conditions or []
    cur = weather.get("current") or {}
    hours = _hours(weather, air)
    stamp = (cur.get("time") or "")[:13]
    now_index = next((i for i, h in enumerate(hours) if h["time"][:13] == stamp), 0)
    days = _days(weather, hours)
    today = days[0] if days else {}
    air_now = (air or {}).get("current") or {}
    words, icon = describe(cur.get("weather_code"), cur.get("is_day", 1))
    env = {"aqi": air_now.get("us_aqi"), "aqi_max": today.get("aqi_max"), "feels_max": today.get("feels_max"),
           "feels_min": today.get("feels_min"), "uv_max": today.get("uv")}
    order = {"bad": 0, "warn": 1, "ok": 2}
    cards = sorted(environment.advice(env, conditions, age) +
                   _extra_cards(days, hours, now_index, air, conditions, has_medicines), key=lambda c: order[c["level"]])
    return {
        "updated": cur.get("time"), "timezone": weather.get("timezone"), "elevation": weather.get("elevation"),
        "now": {"temp": _r(cur.get("temperature_2m")), "feels": _r(cur.get("apparent_temperature")),
                "humidity": cur.get("relative_humidity_2m"), "wind": _r(cur.get("wind_speed_10m")),
                "gusts": _r(cur.get("wind_gusts_10m")), "rain_mm": cur.get("precipitation"), "uv": _r(cur.get("uv_index"), 1),
                "words": words, "icon": icon, "aqi": air_now.get("us_aqi"), "pm2_5": _r(air_now.get("pm2_5"), 1),
                "pm10": _r(air_now.get("pm10"), 1)},
        "hours": [{**h, "temp": _r(h["temp"]), "feels": _r(h["feels"]), "uv": _r(h["uv"], 1), "time": h["time"][11:16],
                   "date": h["time"][:10]} for h in hours[now_index:now_index + 24]],
        "days": days, "best": best_time(hours, now_index), "water": water_goal(today.get("feels_max")),
        "cards": cards, "source": raw["source"], "url": raw["url"],
    }
