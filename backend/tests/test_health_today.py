"""My Health: daily check-in, the Today view, air advice and medicine ingredients."""
from datetime import date, timedelta

from app import integrations
from app.wellbeing import environment
from app.wellbeing.medicines import local_ingredients, shared_ingredients
from app.wellbeing.today import streak
from tests.helpers import new_user

TZ = "?tz=Asia/Karachi"


def test_checkin_is_saved_replaced_and_listed(client):
    h = new_user(client)[0]
    day = date.today().isoformat()
    r = client.put(f"/wellbeing/checkins/{day}", headers=h, json={"mood": 4, "sleep_hours": 7.5, "water_glasses": 6,
                                                                 "symptoms": ["Headache", "headache", " cough "]})
    assert r.status_code == 200, r.text
    assert r.json()["symptoms"] == ["headache", "cough"]
    client.put(f"/wellbeing/checkins/{day}", headers=h, json={"mood": 2})
    rows = client.get("/wellbeing/checkins?days=7", headers=h).json()["checkins"]
    assert len(rows) == 1 and rows[0]["mood"] == 2 and rows[0]["sleep_hours"] is None
    assert client.put(f"/wellbeing/checkins/{day}", headers=h, json={"mood": 9}).status_code == 422
    far = (date.today() - timedelta(days=400)).isoformat()
    assert client.put(f"/wellbeing/checkins/{far}", headers=h, json={"mood": 3}).status_code == 422
    other = new_user(client)[0]
    assert client.get("/wellbeing/checkins", headers=other).json()["checkins"] == []


def test_streak_counts_days_in_a_row():
    today = date(2026, 12, 18)
    days = {(today - timedelta(days=n)).isoformat() for n in (1, 2, 3, 5)}
    assert streak(days, today) == 3  # today not done yet, so it counts from yesterday
    assert streak(days | {today.isoformat()}, today) == 4
    assert streak(set(), today) == 0


def test_overview_shows_latest_readings_and_warnings(client):
    h = new_user(client)[0]
    empty = client.get("/wellbeing/overview" + TZ, headers=h).json()
    assert empty["readings"] == [] and empty["alerts"] == [] and empty["streak"] == 0
    client.post("/wellbeing/readings", headers=h, json={"kind": "blood_pressure", "value": 120, "value2": 80})
    client.post("/wellbeing/readings", headers=h, json={"kind": "blood_pressure", "value": 165, "value2": 100})
    client.post("/wellbeing/medications", headers=h, json={"name": "Panadol", "times": ["00:00"]})
    client.post("/wellbeing/medications", headers=h, json={"name": "Calpol", "times": []})
    client.put(f"/wellbeing/checkins/{date.today().isoformat()}", headers=h, json={"mood": 5})
    d = client.get("/wellbeing/overview" + TZ, headers=h).json()
    bp = d["readings"][0]
    assert bp["show"].startswith("165/100") and bp["change"] == 45 and bp["level"] in ("high", "raised")
    text = " ".join(a["text"] for a in d["alerts"])
    assert "both contain paracetamol" in text and "outside the usual range" in text
    assert d["alerts"][0]["level"] == "bad"
    assert d["medicines"]["total"] == 1 and d["checkin"]["mood"] == 5 and d["streak"] >= 1
    assert len(d["adherence"]["days"]) == 7
    assert client.get("/wellbeing/overview?tz=Mars/Base", headers=h).status_code == 422


def test_medicine_ingredients_from_our_list():
    assert local_ingredients("Panadol") == ["paracetamol"]
    assert local_ingredients("Augmentin 625") == ["amoxicillin", "clavulanate potassium"]
    assert local_ingredients("a made up name") == []
    assert shared_ingredients([("Panadol", ["paracetamol"]), ("Brufen", ["ibuprofen"]),
                               ("Panadol Extra", ["caffeine", "paracetamol"])]) == [
        {"ingredient": "paracetamol", "medicines": ["Panadol", "Panadol Extra"]}]


def test_rxnav_answers_are_read_carefully():
    data = {"approximateGroup": {"candidate": [
        {"name": "Panadol Extra", "rxcui": "1872070", "score": "16.3", "source": "RXNORM"},
        {"name": "Panadol Extra", "rxcui": "1", "score": "15", "source": "RXNORM"},
        {"name": "Rise Prot-72", "rxcui": "2", "score": "2.1", "source": "DRUGBANK"},
        {"rxcui": "3", "score": "13", "source": "MMSL"}]}}
    assert integrations.parse_rxnav_candidates(data) == [{"name": "Panadol Extra", "rxcui": "1872070"}]
    related = {"allRelatedGroup": {"conceptGroup": [
        {"tty": "IN", "conceptProperties": [{"name": "Acetaminophen"}, {"name": "caffeine"}]},
        {"tty": "BN", "conceptProperties": [{"name": "Panadol Extra"}]}]}}
    assert integrations.parse_rxnav_ingredients(related) == ["acetaminophen", "caffeine"]


def test_medicine_found_online_is_checked_for_doubles(client, monkeypatch):
    async def match(name):
        return [{"name": "Tylenol PM", "rxcui": "99"}] if "tylenol" not in name.lower() else []

    async def parts(rxcui):
        return ["acetaminophen", "diphenhydramine"]
    monkeypatch.setattr(integrations, "rxnav_match", match)
    monkeypatch.setattr(integrations, "rxnav_ingredients", parts)
    h = new_user(client)[0]
    r = client.post("/wellbeing/medications", headers=h, json={"name": "Sleep Ease Night", "times": []})
    assert r.json()["ingredients"] == ["diphenhydramine", "paracetamol"]  # acetaminophen is paracetamol
    client.post("/wellbeing/medications", headers=h, json={"name": "Disprol", "times": []})
    alerts = client.get("/wellbeing/overview" + TZ, headers=h).json()["alerts"]
    assert any("paracetamol" in a["text"] and a["level"] == "bad" for a in alerts)
    found = client.get("/wellbeing/medicines/lookup?q=panad", headers=h).json()
    assert "panadol" in found["names"] and found["contains"] == ["paracetamol"]


def test_medicine_saves_even_when_the_service_is_down(client, monkeypatch):
    async def down(_name):
        raise integrations.http.ExternalServiceError("offline")
    monkeypatch.setattr(integrations, "rxnav_match", down)
    h = new_user(client)[0]
    r = client.post("/wellbeing/medications", headers=h, json={"name": "Unknownium", "times": ["08:00"]})
    assert r.status_code == 201 and r.json()["ingredients"] == []
    assert client.get("/wellbeing/medicines/lookup?q=unkno", headers=h).status_code == 200


def test_air_and_heat_advice():
    smog = environment.advice({"aqi": 160, "aqi_max": 179, "feels_max": 19, "feels_min": 7, "uv_max": 3})
    assert len(smog) == 1 and smog[0]["level"] == "bad" and "N95" in smog[0]["text"] and "179" in smog[0]["title"]
    sensitive = environment.advice({"aqi": 120}, ["asthma"])
    assert sensitive[0]["level"] == "bad" and "asthma" in sensitive[0]["text"]
    assert environment.advice({"aqi": 120})[0]["level"] == "warn"
    summer = environment.advice({"aqi": 40, "feels_max": 46, "uv_max": 11})
    assert [c["kind"] for c in summer] == ["heat", "sun", "air"] and summer[0]["level"] == "bad"
    winter = environment.advice({"feels_min": -1})
    assert "heater" in winter[0]["text"]
    assert environment.advice({}) == []


def test_environment_route_uses_a_rounded_place(client, monkeypatch):
    asked = []

    async def fake(lat, lon):
        asked.append((lat, lon))
        return {"aqi": 161, "aqi_max": 179, "feels_max": 19, "feels_min": 7, "uv_max": 3, "source": "x", "url": ""}
    monkeypatch.setattr(integrations, "environment_today", fake)
    h = new_user(client)[0]
    r = client.get("/wellbeing/environment?lat=30.19781&lon=71.46971", headers=h)
    assert r.status_code == 200 and r.json()["cards"][0]["level"] == "bad"
    assert client.get("/wellbeing/environment?lat=99&lon=0", headers=h).status_code == 422

    async def down(lat, lon):
        raise integrations.http.ExternalServiceError("offline")
    monkeypatch.setattr(integrations, "environment_today", down)
    assert client.get("/wellbeing/environment?lat=30&lon=71", headers=h).status_code == 503


def test_export_includes_checkins(client):
    h = new_user(client)[0]
    client.put(f"/wellbeing/checkins/{date.today().isoformat()}", headers=h, json={"mood": 3, "note": "fine"})
    assert client.get("/account/export", headers=h).json()["daily_checkins"][0]["note"] == "fine"
