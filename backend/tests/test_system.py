from tests.conftest import register

def auth(client, email):
    r = register(client, email); assert r.status_code in (200, 201), r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}

def test_system_features_and_mock(client):
    h = auth(client, "sys1@example.com")
    s = client.get("/system/status", headers=h); assert s.status_code == 200 and s.json()["phase"] == 4
    f = client.get("/system/features", headers=h); assert len(f.json()["features"]) == 13
    d = client.get("/discovery/mock", headers=h); assert d.json()["is_mock"] is True

def test_assessment_emergency_and_medication_safety(client):
    h = auth(client, "sys2@example.com")
    e = client.post("/assessment/start", headers=h, json={"text": "I have chest pain"})
    assert e.json()["emergency"] is True
    m = client.post("/medication/info", headers=h, json={"text": "metformin"})
    assert "No personal medicine or dose" in m.json()["safety"]

def test_report_explain_no_diagnosis(client):
    h = auth(client, "sys3@example.com")
    r = client.post("/report/explain", headers=h, json={"text": "Glucose 180 mg/dL cholesterol 220"})
    assert r.status_code == 200 and "does not interpret" in r.json()["safety"]
