import pathlib, uuid
from tests.conftest import register
ROOT = pathlib.Path(__file__).resolve().parents[2]

def hdr(client):
    r = register(client, f"u{uuid.uuid4().hex[:8]}@example.com")
    return {"Authorization": f"Bearer {r.json()['access_token']}"}

def test_fifteen_new_books_present_with_licence():
    files = sorted((ROOT / "library/new-pack-who").glob("who_*.txt"))
    assert len(files) == 15
    for f in files:
        t = f.read_text()
        assert "CC BY-NC-SA 3.0 IGO" in t and "Source: https://www.who.int/" in t

def test_seed_books_loads_and_retrieves(client):
    from app.seed_books import seed_books
    added = seed_books()
    assert added >= 15
    assert seed_books() == 0
    r = client.post("/rag/ask", json={"question": "How can I prevent falls in older people?"}, headers=hdr(client))
    assert r.status_code == 200, r.text
    assert "fall" in r.json()["answer"].lower(), r.json()

def test_delete_conversation(client):
    h = hdr(client)
    r = client.post("/conversations", json={"title": "Delete me"}, headers=h)
    cid = r.json()["id"]
    assert client.delete(f"/conversations/{cid}", headers=h).status_code == 200
    assert client.get(f"/conversations/{cid}", headers=h).status_code == 404
    assert all(c["id"] != cid for c in client.get("/conversations", headers=h).json())
