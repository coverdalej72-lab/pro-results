# Theme settings: PUT /api/profile/theme + /api/auth/me theme/mode persistence
import os
import uuid
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")


@pytest.fixture(scope="module")
def grower():
    email = f"TEST_theme_{uuid.uuid4().hex[:8]}@example.com"
    pw = "ThemePass123!"
    r = requests.post(f"{BASE_URL}/api/auth/register", json={"email": email, "password": pw, "name": "TEST Theme"})
    assert r.status_code in (200, 201), r.text
    d = r.json()
    return {"email": email, "password": pw, "token": d["token"], "user": d["user"]}


def H(t):
    return {"Authorization": f"Bearer {t}"}


def test_register_defaults(grower):
    assert grower["user"]["theme"] == "navy"
    assert grower["user"]["mode"] == "light"


def test_me_defaults(grower):
    r = requests.get(f"{BASE_URL}/api/auth/me", headers=H(grower["token"]))
    assert r.status_code == 200
    assert r.json()["theme"] == "navy" and r.json()["mode"] == "light"


@pytest.mark.parametrize("theme,mode", [("green", "dark"), ("red", "light"), ("red", "dark"), ("navy", "dark")])
def test_update_and_persist(grower, theme, mode):
    r = requests.put(f"{BASE_URL}/api/profile/theme", json={"theme": theme, "mode": mode}, headers=H(grower["token"]))
    assert r.status_code == 200, r.text
    assert r.json()["theme"] == theme and r.json()["mode"] == mode
    assert "_id" not in r.json() and "password_hash" not in r.json()
    me = requests.get(f"{BASE_URL}/api/auth/me", headers=H(grower["token"])).json()
    assert me["theme"] == theme and me["mode"] == mode


def test_persist_after_relogin(grower):
    requests.put(f"{BASE_URL}/api/profile/theme", json={"theme": "green", "mode": "dark"}, headers=H(grower["token"]))
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": grower["email"], "password": grower["password"]})
    assert r.status_code == 200
    assert r.json()["user"]["theme"] == "green" and r.json()["user"]["mode"] == "dark"


@pytest.mark.parametrize("payload", [{"theme": "purple", "mode": "light"}, {"theme": "navy", "mode": "dim"},
                                     {"theme": "", "mode": "dark"}, {"theme": 5, "mode": "light"}])
def test_invalid_422(grower, payload):
    r = requests.put(f"{BASE_URL}/api/profile/theme", json=payload, headers=H(grower["token"]))
    assert r.status_code == 422


def test_unauth_401():
    r = requests.put(f"{BASE_URL}/api/profile/theme", json={"theme": "red", "mode": "dark"})
    assert r.status_code == 401


def test_partial_body_resets_other_field(grower):
    # Documenting behaviour: omitted fields fall back to defaults (navy/light)
    requests.put(f"{BASE_URL}/api/profile/theme", json={"theme": "red", "mode": "dark"}, headers=H(grower["token"]))
    r = requests.put(f"{BASE_URL}/api/profile/theme", json={"mode": "dark"}, headers=H(grower["token"]))
    assert r.status_code == 200
    print("partial body result:", r.json()["theme"], r.json()["mode"])
