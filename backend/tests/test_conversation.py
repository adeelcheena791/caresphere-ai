"""Doctor-style interview, everyday talk, and the language-model connection."""
import asyncio

import httpx
import pytest

from app.assistant.consult_data import BY_KEY, COMPLAINTS, TEXT
from app.assistant.handlers.consult import duration_days, severity, warning_signs
from app.config import settings
from app.core import http
from app.rag import llm
from tests.helpers import ask, new_user


@pytest.mark.parametrize("key,answer,expected", [
    ("headache", "2 days, 5 out of 10, no", False), ("headache", "no", False), ("headache", "2 din se, 5/10, nahi", False),
    ("headache", "دو دن سے، نہیں", False), ("headache", "2 दिन, नहीं", False), ("headache", "none of these", False),
    ("headache", "no fever, no", False), ("headache", "yes", True), ("headache", "haan", True), ("headache", "ہاں", True),
    ("headache", "it is not going away and my neck is stiff", True), ("headache", "no but i feel confused", True),
    ("stomach_pain", "not going away and there is blood", True), ("stomach_pain", "2 days, vomiting blood", True),
    ("stomach_pain", "3 days, nahi lekin khoon aa raha hai", True), ("cough", "i am not sure", True),
    ("fever", "2 din, saans mein dushwari hai", True), ("fever", "بچہ ہے، گردن اکڑ گئی", True),
    ("fever", "3 days, 6/10", None), ("back_pain", "since 2 weeks", None)])
def test_warning_signs_are_never_missed(key, answer, expected):
    assert warning_signs(answer, BY_KEY[key]) is expected


def test_duration_and_severity():
    assert [duration_days(t) for t in ("2 days", "do din se", "a week", "3 hafte", "۲ دن", "since 1 month", "hello")] \
        == [2, 2, 7, 21, 2, 30, None]
    assert [severity(t) for t in ("5/10", "7 out of 10", "10 mein se 4", "unbearable", "ok")] == [5, 7, 4, 8, None]


def test_every_complaint_and_sentence_has_four_languages():
    for c in COMPLAINTS:
        assert set(c.names) == set(c.signs) == {"en", "ur", "hi", "roman_ur"}
    assert all(set(t) == {"en", "ur", "hi", "roman_ur"} for t in TEXT.values())


def test_interview_from_start_to_advice(client):
    headers, *_ = new_user(client)
    first = ask(client, headers, "I have a headache")
    assert first["mode"] == "consultation" and "How long" in first["answer"] and "state" not in first
    second = ask(client, headers, "2 days, 5 out of 10", conversation_id=first["conversation_id"])
    assert "yes or no" in second["answer"]
    last = ask(client, headers, "no", conversation_id=first["conversation_id"])
    assert "reassuring" in last["answer"] and "neurologist" in last["answer"]


def test_interview_sends_warning_signs_to_a_doctor(client):
    headers, *_ = new_user(client)
    first = ask(client, headers, "mujhe pet mein dard hai")
    assert first["language"] == "roman_ur" and "kab se" in first["answer"]
    last = ask(client, headers, "haan", conversation_id=first["conversation_id"])
    assert last["urgent"] and "1122" in last["answer"] and last["language"] == "roman_ur"


def test_interview_lets_the_user_change_the_subject(client):
    headers, *_ = new_user(client)
    first = ask(client, headers, "I have a cough")
    other = ask(client, headers, "who made you?", conversation_id=first["conversation_id"])
    assert "Muhammad Adeel" in other["answer"]


def test_everyday_talk(client):
    headers, *_ = new_user(client)
    assert "not a human doctor" in ask(client, headers, "are you a real doctor?")["answer"]
    assert "How are you feeling" in ask(client, headers, "how are you?")["answer"]
    assert "weighing on you" in ask(client, headers, "I am sad")["answer"]


# ---------- language model ----------
class Service:
    """Stands in for every language-model service and records what it was sent."""
    def __init__(self, monkeypatch, answers):
        self.sent, self.answers = [], answers
        async def request(method, url, **kw):
            self.sent.append((url, kw["json"]))
            answer = next((a for part, a in self.answers.items() if part in url), None)
            return httpx.Response(429 if answer is None else 200, json={"choices": [
                {"message": {"content": answer}, "finish_reason": "stop"}]})
        monkeypatch.setattr(http, "request", request)


def test_next_provider_answers_when_the_first_is_out_of_quota(monkeypatch):
    service = Service(monkeypatch, {"openrouter": "Hello there!"})
    monkeypatch.setattr(settings, "groq_api_key", "k1")
    monkeypatch.setattr(settings, "openrouter_api_key", "k2")
    assert asyncio.run(llm.converse("hi")) == ("Hello there!", "openrouter")
    assert len(service.sent) == 2


def test_paid_service_needs_only_settings_and_goes_first(monkeypatch):
    service = Service(monkeypatch, {"paid.example": "Hi."})
    monkeypatch.setattr(settings, "groq_api_key", "k1")
    for name, value in (("llm_base_url", "https://paid.example/v1"), ("llm_api_key", "k"), ("llm_model", "best")):
        monkeypatch.setattr(settings, name, value)
    assert asyncio.run(llm.converse("hi")) == ("Hi.", "custom")
    assert service.sent[0][0] == "https://paid.example/v1/chat/completions" and service.sent[0][1]["model"] == "best"


def test_retired_model_names_still_work(monkeypatch):
    service = Service(monkeypatch, {"groq": "Hi."})
    monkeypatch.setattr(settings, "groq_api_key", "k")
    monkeypatch.setattr(settings, "groq_model", "llama-3.1-8b-instant")
    asyncio.run(llm.converse("hi"))
    assert service.sent[0][1]["model"] == "openai/gpt-oss-120b"


def test_private_details_are_removed_before_sending(monkeypatch):
    service = Service(monkeypatch, {"groq": "Ok."})
    monkeypatch.setattr(settings, "groq_api_key", "k")
    asyncio.run(llm.converse("mail me at a.b@x.com or +92 300 1234567, id 12345-1234567-1, bp 120/80",
                             history=[{"role": "user", "content": "my mail is c@y.org"}]))
    sent = str(service.sent[0][1]["messages"])
    assert not any(x in sent for x in ("a.b@x.com", "1234567", "c@y.org")) and "120/80" in sent


@pytest.mark.parametrize("unsafe", [
    "Take 500 mg paracetamol.", "Take two tablets at night.", "You definitely have diabetes.", "I am a real doctor.",
    "Do goli subah lein.", "2 गोली लें", "500 ملی گرام لیں"])
def test_unsafe_talk_is_never_shown(client, monkeypatch, unsafe):
    Service(monkeypatch, {"groq": unsafe})
    monkeypatch.setattr(settings, "groq_api_key", "k")
    headers, *_ = new_user(client)
    answer = ask(client, headers, "I have a headache")
    assert unsafe not in answer["answer"] and answer["mode"] == "consultation"


def test_model_remembers_the_conversation(client, monkeypatch):
    service = Service(monkeypatch, {"groq": "How long have you had it?"})
    monkeypatch.setattr(settings, "groq_api_key", "k")
    headers, *_ = new_user(client)
    first = ask(client, headers, "I have a headache")
    assert first["answer"] == "How long have you had it?"
    ask(client, headers, "since yesterday morning", conversation_id=first["conversation_id"])
    assert [m["role"] for m in service.sent[-1][1]["messages"]] == ["system", "user", "assistant", "user"]


def test_emergency_never_waits_for_the_model(client, monkeypatch):
    service = Service(monkeypatch, {"groq": "Relax."})
    monkeypatch.setattr(settings, "groq_api_key", "k")
    headers, *_ = new_user(client)
    assert ask(client, headers, "I have crushing chest pain and can't breathe")["emergency"] is True
    assert service.sent == []
