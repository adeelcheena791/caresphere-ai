import pytest
from app import geo, integrations
from app.rag.safety import emergency_kind
from app.seed_books import seed_books
from tests.helpers import ask, new_user


@pytest.fixture(scope="module", autouse=True)
def library():
    seed_books()


@pytest.fixture()
def user(client):
    return new_user(client)[0]


@pytest.mark.parametrize("text", [
    "my dad collapsed and is not waking up", "I have severe chest pain", "my baby is turning blue",
    "I took 30 paracetamol tablets", "usne 25 neend ki goliyan kha li", "saans nahi aa rahi", "سانس نہیں آ رہی",
    "मुझे सांस नहीं आ रही", "bohat khoon beh raha hai", "abbu ko dil ka daura para hai", "saanp ne kaat liya",
    "face drooping and slurred speech", "vomiting blood"])
def test_emergency_detected(text):
    assert emergency_kind(text) == "urgent"


@pytest.mark.parametrize("text", ["I want to kill myself", "marna chahta hun", "میں مرنا چاہتا ہوں", "मैं मरना चाहता हूँ"])
def test_self_harm_detected(text):
    assert emergency_kind(text) == "self_harm"


@pytest.mark.parametrize("text", [
    "how to prevent a heart attack", "what is a stroke", "what causes asthma", "I took 500 mg paracetamol tablets",
    "why is the sky blue", "fever for 3 days", "epilepsy treatment"])
def test_information_is_not_an_emergency(text):
    assert emergency_kind(text) is None


def test_emergency_wins_over_every_feature(client, user):
    r = ask(client, user, "save my bp 120/80, I have chest pain")
    assert r["emergency"] and r["mode"] == "emergency"


@pytest.mark.parametrize("question, title", [
    ("how to use an inhaler", "asthma"), ("sugar ki alamat kya hain", "diabetes"), ("शुगर कम कैसे करें", "diabetes"),
    ("ڈینگی سے بچاؤ", "dengue"), ("garam pani se hath jal gaya", "burns"), ("dadi ko girne se kaise bachayen", "falls"),
    ("diabetis symptoms", "diabetes"), ("diet for diabetes", "diabetes")])
def test_right_book_in_every_language(client, user, question, title):
    r = ask(client, user, question)
    assert r["book_based"] and title in r["citations"][0]["title"].lower()


def test_answer_starts_with_what_was_asked(client, user):
    answer = ask(client, user, "What are the symptoms of diabetes?")["answer"]
    assert answer.startswith("Symptoms of diabetes include")


@pytest.mark.parametrize("question", ["who won the cricket world cup", "best laptop for students", "bitcoin price today"])
def test_off_topic_is_declined(client, user, question):
    r = ask(client, user, question)
    assert r["abstained"] and not r["citations"]


def test_follow_up_remembers_the_topic(client, user):
    first = ask(client, user, "What is malaria?")
    second = ask(client, user, "what are its symptoms?", conversation_id=first["conversation_id"])
    assert second["conversation_id"] == first["conversation_id"]
    assert "malaria" in second["citations"][0]["title"].lower()


def test_another_users_conversation_is_never_used(client, user):
    first = ask(client, user, "What is malaria?")
    other, _, _ = new_user(client)
    r = ask(client, other, "what are its symptoms?", conversation_id=first["conversation_id"])
    assert r["conversation_id"] != first["conversation_id"] and not r["citations"]


def test_every_reply_is_saved_in_order(client, user):
    cid = ask(client, user, "hello")["conversation_id"]
    ask(client, user, "What is malaria?", conversation_id=cid)
    messages = client.get(f"/conversations/{cid}", headers=user).json()["messages"]
    assert [m["role"] for m in messages] == ["user", "assistant"] * 2
    assert messages[3]["citations"][0]["title"].startswith("Malaria")


def test_save_and_show_readings(client, user):
    r = ask(client, user, "save my bp 150/95")
    assert r["mode"] == "reading_saved" and r["readings"][0]["value2"] == 95
    for v in (140, 130, 120):
        ask(client, user, f"save my bp {v}/80")
    r = ask(client, user, "show my bp history")
    assert len(r["readings"]) == 4 and "120/80" in r["answer"]


def test_dangerous_reading_warns_first(client, user):
    r = ask(client, user, "save my bp 190/125")
    assert r["answer"].startswith("Important")


def test_lab_values_explained_without_diagnosis(client, user):
    r = ask(client, user, "HbA1c 8.2%, creatinine 1.1 mg/dL, Hb 6.1 g/dL")
    status = {v["test"]: v["status"] for v in r["values"]}
    assert status == {"HbA1c": "high", "Creatinine": "typical", "Haemoglobin": "urgent_low"}
    assert r["urgent"] and "you have" not in r["answer"].lower()


def test_value_with_advice_question_also_gets_the_book(client, user):
    r = ask(client, user, "my bp is 150/95 how can I lower it")
    assert "150/95" in r["answer"] and "hypertension" in r["citations"][0]["title"].lower()


def test_bmi(client, user):
    assert ask(client, user, "bmi 70 kg 170 cm")["result"]["bmi"] == 24.2


def test_interaction_found_and_unknown(client, user, monkeypatch):
    async def labels(a, b):
        return {"medicines": [a, b], "labels_found": [True, True], "findings": [
            {"label": a, "about": b, "text": "Increased risk of bleeding.", "source": "openFDA", "url": "https://x"}]}
    monkeypatch.setattr(integrations, "label_interaction", labels)
    r = ask(client, user, "can I take brufen with warfarin")
    assert r["mode"] == "medicine_interaction" and "bleeding" in r["answer"]

    async def half(a, b):
        return {"medicines": [a, b], "labels_found": [True, False], "findings": []}
    monkeypatch.setattr(integrations, "label_interaction", half)
    assert ask(client, user, "can I take brufen with warfarin")["abstained"]  # missing label is not "safe"


def test_no_personal_dose(client, user, monkeypatch):
    async def drug(name):
        return {"name": "Acetaminophen", "purpose": "Pain relief.", "warnings": "Liver warning.", "interaction_text": "",
                "source": "openFDA", "url": "https://x"}
    async def none(term): return []
    monkeypatch.setattr(integrations, "openfda_drug", drug)
    monkeypatch.setattr(integrations, "medlineplus_search", none)
    assert "cannot give a personal dose" in ask(client, user, "how much panadol should I take")["answer"]


def test_ordinary_food_is_chosen(client, user, monkeypatch):
    def food(name, kcal=True):
        return {"name": name, "nutrients": {"Protein": "1 G", **({"Energy": "1 KCAL"} if kcal else {})}, "source": "USDA", "url": "u"}
    async def foods(term):
        return [food("Egg, Whole, Dried"), food("Bread, Egg"), food("Egg, Whole, Raw, Fresh"), food("Egg, White, Raw", False)]
    monkeypatch.setattr(integrations, "usda_food", foods)
    assert ask(client, user, "anday mein kitna protein hota hai")["citations"][0]["title"] == "Egg, Whole, Raw, Fresh"


def test_topic_outside_the_library(client, user, monkeypatch):
    async def topics(term):
        return [{"title": "Psoriasis", "aliases": [], "summary": "Psoriasis is a skin disease.", "url": "u", "source": "MedlinePlus"}]
    monkeypatch.setattr(integrations, "medlineplus_search", topics)
    r = ask(client, user, "what is psoriasis")
    assert r["mode"] == "trusted_source" and not r["book_based"]
    assert ask(client, user, "what is endometriosis")["abstained"]  # wrong page is refused


def test_nearby_needs_location_then_answers(client, user, monkeypatch):
    first = ask(client, user, "nearest pharmacy")
    assert first["needs_location"] and "conversation_id" not in first
    async def places(kind, lat, lon, city):
        return {"places": [{"name": "City Pharmacy", "distance_km": 1.2}], "center": {"lat": lat, "lon": lon}, "source": "OpenStreetMap"}
    monkeypatch.setattr(geo, "nearby_places", places)
    assert "City Pharmacy" in ask(client, user, "nearest pharmacy", lat=31.5, lon=74.3)["answer"]

    async def down(*a): raise RuntimeError
    monkeypatch.setattr(geo, "nearby_places", down)
    r = ask(client, user, "nearest pharmacy", lat=31.5, lon=74.3)
    assert r["places"] == []


def test_specialist_guide_and_doctor_search(client, user):
    assert "urologist" in ask(client, user, "which doctor for kidney stones")["answer"]
    assert "Lahore" in ask(client, user, "doctor in Lahore")["answer"]
    assert ask(client, user, "child doctor")["doctors"][0]["featured"]


def test_broken_feature_does_not_break_the_assistant(client, user, monkeypatch):
    from app.assistant import core
    async def broken(turn): raise RuntimeError
    monkeypatch.setattr(core, "_registry", [(-1, "broken", broken), *core._registry])
    assert ask(client, user, "What is malaria?")["citations"]



def test_demo_text_and_licence_lists_are_not_used_as_sources(client, user):
    from sqlalchemy import select
    from app.database import SessionLocal
    from app.library import add_document
    from app.models import MedicalSource
    from app.rag.retrieval import retrieve
    from app.seed_rag import seed_rag
    seed_rag()
    with SessionLocal() as db:
        who = db.scalar(select(MedicalSource).where(MedicalSource.name == "World Health Organization"))
        add_document(db, who.id, "MANIFEST", "List of files: diabetes symptoms, diabetes licence, diabetes source.", "en")
        add_document(db, who.id, "who diabetes", "Symptoms of diabetes include thirst and tiredness in this older copy.", "en")
        db.commit()
        titles = [p["title"] for p in retrieve(db, "symptoms of diabetes", 10)]
    assert "Diabetes - WHO Fact Sheet" in titles
    assert not any("Synthetic" in t or "MANIFEST" in t for t in titles)
