"""Weather & Health: forecast turned into guidance, best time outside, water goal."""
import asyncio

from app import integrations
from app.wellbeing import weather
from tests.helpers import new_user


def week(feels=(9, 30), aqi=60, code=1, rain=0, uv=3, pollen=None, wind=12, days=7):
    """A made-up week in the shape Open-Meteo sends, with hours 00..23 each day."""
    dates = [f"2026-12-{18 + d:02d}" for d in range(days)]
    times = [f"{d}T{h:02d}:00" for d in dates for h in range(24)]
    # coolest at 6:00, warmest at 15:00
    feel = [feels[0] + (feels[1] - feels[0]) * max(0, 1 - abs(int(t[11:13]) - 15) / 9) for t in times]
    hourly = {"time": times, "temperature_2m": feel, "apparent_temperature": feel,
              "precipitation_probability": [rain] * len(times), "weather_code": [code] * len(times),
              "uv_index": [uv if 10 <= int(t[11:13]) <= 15 else 0 for t in times],
              "is_day": [1 if 7 <= int(t[11:13]) <= 17 else 0 for t in times]}
    daily = {"time": dates, "weather_code": [code] * days, "temperature_2m_max": [max(feels)] * days,
             "temperature_2m_min": [min(feels)] * days, "apparent_temperature_max": [max(feels)] * days,
             "apparent_temperature_min": [min(feels)] * days, "precipitation_sum": [rain / 10] * days,
             "precipitation_probability_max": [rain] * days, "uv_index_max": [uv] * days,
             "sunrise": [f"{d}T07:01" for d in dates], "sunset": [f"{d}T17:20" for d in dates],
             "wind_speed_10m_max": [wind] * days}
    air_hourly = {"time": times[:120], "us_aqi": [aqi] * 120}
    if pollen:
        air_hourly["grass_pollen"] = [pollen] * 120
    return {"weather": {"timezone": "Asia/Karachi", "elevation": 220,
                        "current": {"time": "2026-12-18T08:30", "temperature_2m": 12.4, "apparent_temperature": 11.6,
                                    "relative_humidity_2m": 80, "weather_code": code, "wind_speed_10m": 4,
                                    "wind_gusts_10m": 9, "precipitation": 0, "is_day": 1, "uv_index": 1},
                        "hourly": hourly, "daily": daily},
            "air": {"current": {"us_aqi": aqi, "pm2_5": 20.04, "pm10": 30}, "hourly": air_hourly},
            "source": integrations.METEO_SOURCE, "url": "https://open-meteo.com/"}


def test_now_hours_and_days_are_built_from_the_source():
    v = weather.build(week())
    assert v["now"]["temp"] == 12 and v["now"]["words"] == "Mostly clear" and v["now"]["aqi"] == 60
    assert len(v["hours"]) == 24 and v["hours"][0]["time"] == "08:00" and v["hours"][0]["aqi"] == 60
    assert len(v["days"]) == 7 and v["days"][0]["sunrise"] == "07:01" and v["days"][0]["aqi_max"] == 60
    assert v["days"][6]["aqi_max"] is None  # air forecast covers only 5 days: nothing is made up


def test_best_time_avoids_heat_and_moves_to_tomorrow_when_needed():
    hot = weather.build(week(feels=(24, 42)))
    assert hot["best"]["when"] == "today" and hot["best"]["start"] in ("08:00", "16:00") and not hot["best"]["indoors"]
    late = week()
    late["weather"]["current"]["time"] = "2026-12-18T17:10"  # only one daylight hour left today
    assert weather.build(late)["best"]["when"] == "tomorrow"
    smog = weather.build(week(aqi=190))["best"]
    assert smog["indoors"] and "air is unhealthy" in smog["note"]


def test_water_goal_rises_with_heat():
    assert weather.water_goal(20)["glasses"] == 8
    assert weather.water_goal(36)["litres"] == 3.0
    assert weather.water_goal(44)["glasses"] == 14
    assert "kidney" in weather.water_goal(None)["note"]


def test_day_flags_and_health_cards():
    v = weather.build(week(feels=(28, 43), aqi=170, uv=9, code=95, rain=80, pollen=120, wind=60),
                      ["asthma"], has_medicines=True)
    flags = {f["text"] for f in v["days"][0]["flags"]}
    assert {"Dangerous heat", "Poor air", "Strong sun", "Storms"} <= flags
    kinds = [c["kind"] for c in v["cards"]]
    assert {"air", "heat", "sun", "storm", "wind", "pollen", "mosquito", "medicine"} <= set(kinds)
    assert v["cards"][0]["level"] == "bad"  # most serious first
    calm = weather.build(week(feels=(8, 18), aqi=40))
    assert [c["level"] for c in calm["cards"]] == ["ok"] and calm["days"][0]["flags"] == []


def test_weather_route_rounds_the_place_and_adds_todays_water(client, monkeypatch):
    asked = []

    async def fake(lat, lon):
        asked.append((lat, lon))
        return week()
    monkeypatch.setattr(integrations, "weather_week", fake)
    h = new_user(client)[0]
    client.put("/wellbeing/checkins/2026-12-18", headers=h, json={"water_glasses": 5})
    r = client.get("/wellbeing/weather?lat=31.5204&lon=74.3587", headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["water"]["logged"] == 5 and body["best"] and body["info"]
    assert client.get("/wellbeing/weather?lat=95&lon=0", headers=h).status_code == 422
    assert client.get("/wellbeing/weather?lat=1&lon=1").status_code == 401

    async def down(lat, lon):
        raise integrations.http.ExternalServiceError("down")
    monkeypatch.setattr(integrations, "weather_week", down)
    assert client.get("/wellbeing/weather?lat=1&lon=1", headers=h).status_code == 503


def test_place_search(client, monkeypatch):
    async def fake(name):
        return [{"name": "Multan", "area": "Punjab, Pakistan", "lat": 30.2, "lon": 71.47}]
    monkeypatch.setattr(integrations, "find_places", fake)
    h = new_user(client)[0]
    assert client.get("/wellbeing/places?q=Mul", headers=h).json()["places"][0]["name"] == "Multan"
    assert client.get("/wellbeing/places?q=M", headers=h).status_code == 422


def test_weather_week_sends_a_rounded_place(monkeypatch):
    sent = []

    async def fake_get(url, params=None, cache_key="", ttl=None):
        sent.append(params)
        return {"current": {}} if "forecast" in url else None
    monkeypatch.setattr(integrations, "_get_json", fake_get)
    out = asyncio.run(integrations.weather_week(31.520412, 74.358749))
    assert {(p["latitude"], p["longitude"]) for p in sent} == {(31.52, 74.36)}
    assert out["air"] is None and out["weather"] == {"current": {}}


def test_last_good_forecast_is_used_during_a_short_outage(monkeypatch):
    calls = {"n": 0}

    async def flaky(url, params=None, cache_key="", ttl=None):
        calls["n"] += 1
        if calls["n"] > 2:
            raise integrations.http.ExternalServiceError("down")
        return {"current": {"time": "x"}}
    monkeypatch.setattr(integrations, "_get_json", flaky)
    integrations._last_good.clear()
    first = asyncio.run(integrations.weather_week(10.0, 20.0))
    assert not first.get("stale")
    again = asyncio.run(integrations.weather_week(10.0, 20.0))
    assert again["stale"] and again["weather"] == {"current": {"time": "x"}}
