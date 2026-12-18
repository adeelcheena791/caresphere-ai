"""One home reading gets clear first steps, in every language, and never a dose."""
import re

import pytest

from app.wellbeing.advice import STEPS
from tests.helpers import ask, new_user


def test_every_step_has_four_languages_and_no_dose():
    for key, texts in STEPS.items():
        assert set(texts) == {"en", "ur", "hi", "roman_ur"}, key
        assert not re.search(r"\d\s*(mg|ml|tablet|unit)\b", " ".join(texts.values()), re.I), key


@pytest.mark.parametrize("question, expected", [
    ("mera sugar 250 hai kya karun", "extra dose hargiz na lein"),
    ("my sugar is 250 what should I do?", "never an extra dose"),
    ("my blood sugar is 60", "15 minutes"),
    ("میری شوگر 250 ہے کیا کروں", "اضافی خوراک ہرگز نہ لیں"),
    ("my blood pressure is 160/100", "5 minutes"),
    ("my temperature is 39 C", "more than 3 days"),
])
def test_one_reading_says_what_to_do_now(client, question, expected):
    answer = ask(client, new_user(client)[0], question)
    assert expected in answer["answer"], answer["answer"]


def test_urgent_value_comes_first(client):
    answer = ask(client, new_user(client)[0], "my blood pressure is 190/125 what should I do")
    assert answer["urgent"] and answer["answer"].index("190/125") > 0 and "5 minutes" in answer["answer"]


def test_saved_chat_keeps_the_map_but_not_the_exact_position(client, monkeypatch):
    from app import geo

    async def fake(kind, lat, lon, city=""):
        return {"places": [{"name": "Shifa", "kind": kind, "lat": 30.2, "lon": 71.5, "address": "", "distance_km": 1, "phone": "",
                            "opening_hours": "", "directions_url": "https://example.org", "map_url": ""}],
                "center": {"lat": 30.197812, "lon": 71.469734}, "source": "OpenStreetMap"}
    monkeypatch.setattr(geo, "nearby_places", fake)
    user = new_user(client)[0]
    d = ask(client, user, "find nearest hospital", lat=30.197812, lon=71.469734)
    saved = client.get(f"/conversations/{d['conversation_id']}", headers=user).json()["messages"][-1]
    assert saved["places"] and saved["center"] == {"lat": 30.2, "lon": 71.47}


def test_paid_service_with_a_newer_request_format(monkeypatch, caplog):
    import asyncio

    import httpx

    from app.config import settings
    from app.rag import llm
    seen = []

    async def newer_model(method, url, json=None, **_):
        seen.append(set(json))
        if "temperature" in json or "max_tokens" in json:
            return httpx.Response(400, json={"error": "unsupported"})
        return httpx.Response(200, json={"choices": [{"message": {"content": "Hello there"}, "finish_reason": "stop"}]})
    monkeypatch.setattr(llm.http, "request", newer_model)
    for key, value in (("llm_base_url", "https://paid.example/v1"), ("llm_api_key", "k-secret"), ("llm_model", "new-model")):
        monkeypatch.setattr(settings, key, value)
    assert asyncio.run(llm._call("custom", [{"role": "user", "content": "hi"}], 0.4)) == "Hello there"
    assert asyncio.run(llm._call("custom", [{"role": "user", "content": "hi again"}], 0.4)) == "Hello there"
    assert len(seen) == 4, "the accepted format must be remembered"

    async def wrong_key(*_, **__):
        return httpx.Response(401, json={"error": "bad key k-secret"})
    monkeypatch.setattr(llm.http, "request", wrong_key)
    with caplog.at_level("WARNING"):
        assert asyncio.run(llm._call("custom", [{"role": "user", "content": "private words"}], 0.4)) is None
    assert "the key is wrong" in caplog.text and "k-secret" not in caplog.text and "private words" not in caplog.text
