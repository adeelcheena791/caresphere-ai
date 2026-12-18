import asyncio, io, uuid
from conftest import register
from app.rag.evidence import detect_category, validate_answer, confidence
from app.rag.text import normalize, detect_language
from app import integrations

def auth(client):
    email = f"u{uuid.uuid4().hex[:8]}@demo.caresphere.ai"
    r = register(client, email)
    return {"Authorization": f"Bearer {r.json()['access_token']}"}

def test_categories():
    assert detect_category("which doctors are available") == "doctors"
    assert detect_category("nearest pharmacy near me") == "nearby"
    assert detect_category("what is paracetamol medicine used for") == "medicine"
    assert detect_category("protein in egg nutrition") == "nutrition"
    assert detect_category("daily exercise walking benefit") == "activity"
    assert detect_category("mujhe bukhar aur sar dard hai") == "symptoms"
    assert detect_category("research study on diabetes") == "literature"
    assert detect_category("what can caresphere do") == "app"
    assert detect_category("how does the heart work") == "health_education"

def test_roman_urdu_normalization():
    assert "bukhaar" in normalize("mujhe tez bukhar hai")
    assert "sar dard" in normalize("sardard hai")
    assert detect_language("mujhe bukhar hai aur dard hai") == "roman_ur"

def test_citation_validation():
    passages = [{"text": "Drink water. Rest helps recovery in 3 days."}]
    assert validate_answer("Rest helps recovery in 3 days [1].", passages)["ok"]
    assert not validate_answer("Rest helps recovery.", passages)["ok"]  # no citation
    assert not validate_answer("Take 500 mg daily [1].", passages)["ok"]  # invented number
    assert not validate_answer("This cures everything forever and ever [1]. "
                               "You will never be sick again in your whole life.", passages)["ok"]
    assert confidence(0.5) == "high" and confidence(0.01) == "low"

def test_adapter_parsers():
    med = integrations.parse_medlineplus({"nlmSearchResult": {"list": {"document": [
        {"url": "https://medlineplus.gov/x.html", "content": [
            {"name": "title", "content": "Diabetes"}, {"name": "FullSummary", "content": "<p>About diabetes.</p>"}]}]}}})
    assert med[0]["title"] == "Diabetes" and "MedlinePlus" in med[0]["source"]
    drug = integrations.parse_openfda({"results": [{"openfda": {"generic_name": ["paracetamol"]},
                                      "purpose": ["Pain reliever"], "warnings": ["Liver warning"]}]})
    assert drug["name"] == "Paracetamol" and "openFDA" in drug["source"]
    assert integrations.parse_openfda({"results": []}) is None
    papers = integrations.parse_pubmed({}, {"result": {"uids": ["123"], "123": {
        "title": "A study", "fulljournalname": "Journal", "pubdate": "2026"}}})
    assert papers[0]["url"].endswith("/123/")
    foods = integrations.parse_usda({"foods": [{"description": "EGG", "fdcId": 1, "foodNutrients": [
        {"nutrientName": "Protein", "value": 13, "unitName": "G"}]}]})
    assert foods[0]["nutrients"]["Protein"] == "13 G"
    places = integrations.parse_google_places({"results": [{"name": "Clinic A", "vicinity": "Road 1",
        "geometry": {"location": {"lat": 31.51, "lng": 74.35}}}]}, 31.50, 74.34)
    assert places[0]["name"] == "Clinic A" and places[0]["distance_km"] > 0

def test_no_key_adapters_honest():
    assert asyncio.run(integrations.usda_food("egg")) == [] or integrations.settings.usda_api_key
    assert asyncio.run(integrations.google_nearby("pharmacy", 31.5, 74.3)) == [] or integrations.settings.google_maps_api_key
    status = integrations.integration_status()
    assert "medlineplus" in status and "google_maps" in status

def test_abstention_unsupported_question(client):
    h = auth(client)
    r = client.post("/rag/ask", headers=h, json={"question": "zxqv wobble quantum banana spaceship recipe"})
    assert r.status_code == 200
    assert r.json()["abstained"] is True and r.json()["citations"] == []

def test_doctor_edit_and_photo(client):
    h = auth(client)
    r = client.post("/doctors/submit", headers=h, json={
        "full_name": "Dr Test", "specialty": "General", "qualifications": "MBBS",
        "mobile": "+920000000000", "whatsapp": "920000000000", "registration": "TEST-1"})
    assert r.status_code == 201 and r.json()["status"] == "pending"
    did = r.json()["id"]
    # not public while pending
    names = [d["full_name"] for d in client.get("/doctors", headers=h).json()["doctors"]]
    assert "Dr Test" not in names
    # owner edit works, other user cannot
    r = client.patch(f"/doctors/{did}", headers=h, json={"full_name": "Dr Test Edited", "specialty": "General"})
    assert r.status_code == 200
    h2 = auth(client)
    assert client.patch(f"/doctors/{did}", headers=h2, json={"full_name": "Hacked"}).status_code == 403
    # photo: real png ok, fake rejected
    png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100
    r = client.post(f"/doctors/{did}/photo", headers=h,
                    files={"file": ("p.png", io.BytesIO(png), "image/png")})
    assert r.status_code == 200 and r.json()["photo_url"].startswith("/doctor-photos/")
    r = client.post(f"/doctors/{did}/photo", headers=h,
                    files={"file": ("p.png", io.BytesIO(b"not an image"), "image/png")})
    assert r.status_code == 422

def test_maps_fallback_no_location(client):
    h = auth(client)
    r = client.post("/rag/ask", headers=h, json={"question": "find nearest pharmacy near me"})
    assert r.json()["needs_location"] is True

def test_protein_question_routes_nutrition_not_books(client, monkeypatch):
    from app import integrations as integ
    async def fake_usda(term):
        assert "chicken" in term and "protein" not in term
        return [{"name": "Chicken Breast", "nutrients": {"Protein": "31 G"},
                 "source": "USDA FoodData Central", "url": "https://fdc.nal.usda.gov/x"}]
    monkeypatch.setattr(integ, "usda_food", fake_usda)
    h = auth(client)
    body = client.post("/rag/ask", headers=h,
                       json={"question": "How much protein in chicken breast?"}).json()
    assert body["abstained"] is False and "31 G" in body["answer"], body
    assert "COPD" not in body["answer"] and "Licence" not in body["answer"]

def test_protein_question_no_usda_honest_fallback(client, monkeypatch):
    from app import integrations as integ
    async def no_usda(term):
        return []
    monkeypatch.setattr(integ, "usda_food", no_usda)
    h = auth(client)
    body = client.post("/rag/ask", headers=h,
                       json={"question": "How much protein in chicken breast?"}).json()
    assert body["abstained"] is True and body["citations"] == [], body
    assert "COPD" not in body["answer"]

def test_licence_header_stripped_from_excerpt():
    from app.rag.text import strip_source_header
    raw = ("COPD - WHO Fact Sheet (adapted) Adaptation of an original work by the "
           "World Health Organization (WHO). Source: https://www.who.int/x "
           "Licence: CC BY-NC-SA 3.0 IGO. Non-commercial research prototype use. "
           "This adaptation is not endorsed by WHO. CareSphere is not medical "
           "advice; consult a healthcare professional. COPD is a lung disease.")
    out = strip_source_header(raw)
    assert out.startswith("COPD is a lung disease"), out
    assert "Licence" not in out and "who.int" not in out

def test_copd_question_still_answered(client):
    from app.seed_rag import seed_rag
    seed_rag()
    h = auth(client)
    body = client.post("/rag/ask", headers=h,
                       json={"question": "What are symptoms of diabetes?"}).json()
    assert body["abstained"] is False and body["citations"], body
    assert "Licence" not in body["answer"]
