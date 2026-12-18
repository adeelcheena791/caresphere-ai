from tests.conftest import register

def test_register_login_me(client):
    r = register(client, "a@demo.caresphere.ai")
    assert r.status_code == 201, r.text
    token = r.json()["access_token"]
    assert r.json()["user"]["roles"] == ["patient"]
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200 and me.json()["email"] == "a@demo.caresphere.ai"
    bad = client.post("/auth/login", json={"email": "a@demo.caresphere.ai", "password": "wrong-password"})
    assert bad.status_code == 401
    ok = client.post("/auth/login", json={"email": "a@demo.caresphere.ai", "password": "StrongPass123"})
    assert ok.status_code == 200

def test_duplicate_email_and_weak_password(client):
    register(client, "dup@demo.caresphere.ai")
    assert register(client, "dup@demo.caresphere.ai").status_code == 409
    weak = client.post("/auth/register", json={"email": "weak@demo.caresphere.ai", "password": "short"})
    assert weak.status_code == 422

def test_refresh_rotation_and_csrf(client):
    r = register(client, "refresh@demo.caresphere.ai")
    csrf = r.json()["csrf_token"]
    no_csrf = client.post("/auth/refresh")
    assert no_csrf.status_code == 403
    ok = client.post("/auth/refresh", headers={"X-CSRF-Token": csrf})
    assert ok.status_code == 200, ok.text
    assert ok.json()["access_token"]

def test_password_reset_dev_flow(client):
    register(client, "reset@demo.caresphere.ai")
    req = client.post("/auth/password-reset/request", json={"email": "reset@demo.caresphere.ai"})
    assert req.status_code == 200
    token = req.json()["dev_only_reset_token"]
    done = client.post("/auth/password-reset/confirm", json={"token": token, "new_password": "NewStrong123"})
    assert done.status_code == 200
    reuse = client.post("/auth/password-reset/confirm", json={"token": token, "new_password": "Another12345"})
    assert reuse.status_code == 400
    login = client.post("/auth/login", json={"email": "reset@demo.caresphere.ai", "password": "NewStrong123"})
    assert login.status_code == 200

def test_reset_request_enumeration_safe(client):
    r = client.post("/auth/password-reset/request", json={"email": "nobody@demo.caresphere.ai"})
    assert r.status_code == 200
    assert "dev_only_reset_token" not in r.json()
