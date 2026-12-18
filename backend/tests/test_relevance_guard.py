import uuid
from conftest import register
from app import integrations
from app.rag.evidence import is_relevant, relevance

def auth(client):
    r = register(client, f"u{uuid.uuid4().hex[:8]}@demo.caresphere.ai")
    return {"Authorization": f"Bearer {r.json()['access_token']}"}

def ask(client, h, q, **kw):
    return client.post("/rag/ask", headers=h, json={"question": q, **kw}).json()

def test_relevance_helper():
    assert relevance("protein in chicken breast", "COPD lung disease cough") == 0
    assert is_relevant("diabetes symptoms", "Diabetes symptoms include thirst")
    assert not is_relevant("metformin medicine", "Asthma inhaler guide")

def test_food_wrong_usda_result_rejected(client, monkeypatch):
    async def wrong(term):
        return [{"name": "Cola Drink", "nutrients": {"Protein": "0 G"},
                 "source": "USDA FoodData Central", "url": "https://x"}]
    monkeypatch.setattr(integrations, "usda_food", wrong)
    body = ask(client, auth(client), "How much protein in chicken breast?")
    assert body["abstained"] is True and "Cola" not in body["answer"], body

def test_medicine_unknown_honest(client, monkeypatch):
    async def no_drug(name): return None
    async def wrong_topic(term):
        return [{"title": "Asthma", "summary": "Asthma is a lung condition.",
                 "url": "https://x", "source": "MedlinePlus"}]
    monkeypatch.setattr(integrations, "openfda_drug", no_drug)
    monkeypatch.setattr(integrations, "medlineplus_search", wrong_topic)
    body = ask(client, auth(client), "What is zorblaxin medicine used for?")
    assert body["abstained"] is True and "Asthma" not in body["answer"], body

def test_medicine_known_still_answered(client, monkeypatch):
    async def drug(name):
        return {"name": "Metformin", "purpose": "Helps control blood sugar.",
                "warnings": "Kidney warning.", "source": "openFDA", "url": "https://x"}
    async def no_topics(term): return []
    monkeypatch.setattr(integrations, "openfda_drug", drug)
    monkeypatch.setattr(integrations, "medlineplus_search", no_topics)
    body = ask(client, auth(client), "What is metformin medicine used for?")
    assert body["abstained"] is False and "Metformin" in body["answer"], body

def test_research_irrelevant_papers_rejected(client, monkeypatch):
    async def papers(term):
        return [{"title": "Ocean tides and lunar cycles", "journal": "J", "date": "2026",
                 "url": "https://x", "source": "PubMed (NCBI)"}]
    monkeypatch.setattr(integrations, "pubmed_search", papers)
    body = ask(client, auth(client), "research study on dengue fever treatment")
    assert body["abstained"] is True and "Ocean" not in body["answer"], body

def test_disease_question_relevant_book(client):
    from app.seed_rag import seed_rag
    seed_rag()
    body = ask(client, auth(client), "What are symptoms of diabetes?")
    assert body["abstained"] is False and "diabetes" in body["answer"].lower(), body

def test_exercise_unknown_topic_no_wrong_excerpt(client):
    from app.seed_rag import seed_rag
    seed_rag()
    body = ask(client, auth(client), "exercise routine for zorblax syndrome recovery")
    assert body["abstained"] is True, body

def test_unknown_topic_abstains(client):
    body = ask(client, auth(client), "quantum banana spaceship zorblax recipe")
    assert body["abstained"] is True and body["citations"] == [], body

def test_doctor_specialty_not_available_honest(client):
    body = ask(client, auth(client), "Which cardiologist doctor is available?")
    assert "do not have a verified cardiologist" in body["answer"], body
    assert body.get("doctors") == []

def test_doctor_city_not_available_honest(client):
    body = ask(client, auth(client), "Find a doctor in Karachi")
    assert "do not have a verified doctor listed" in body["answer"], body
