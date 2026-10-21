# Settings / farm profile + background photo tests (iteration 16)
import os
import uuid
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
IMG_JPG = "/app/frontend/public/modern-farm.jpg"
IMG_JPG2 = "/app/frontend/public/my-farm.jpg"


def _register(tag):
    email = f"test_{tag}_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!", "name": f"TEST_{tag}"})
    assert r.status_code == 200, r.text
    tok = r.json()["token"]
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {tok}"})
    return s, r.json()["user"]


@pytest.fixture(scope="module")
def user_a():
    return _register("profa")


@pytest.fixture(scope="module")
def user_b():
    return _register("profb")


# Profile defaults
def test_me_defaults(user_a):
    s, _ = user_a
    me = s.get(f"{API}/auth/me").json()
    assert me["business_name"] == ""
    assert me["integrator"] == "baiada"
    assert me["has_background"] is False


# Profile update with apply_to_farms
def test_profile_apply_to_farms(user_a):
    s, _ = user_a
    f1 = s.post(f"{API}/farms", json={"name": "TEST_F1", "integrator": "baiada", "sheds": [{"label": "1"}]})
    f2 = s.post(f"{API}/farms", json={"name": "TEST_F2", "integrator": "baiada", "sheds": [{"label": "1"}]})
    assert f1.status_code == 200 and f2.status_code == 200, f1.text
    r = s.put(f"{API}/profile", json={"name": "TEST Name", "business_name": "TEST Double B", "integrator": "inghams", "apply_to_farms": True})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["business_name"] == "TEST Double B" and d["integrator"] == "inghams" and d["name"] == "TEST Name"
    me = s.get(f"{API}/auth/me").json()
    assert me["business_name"] == "TEST Double B" and me["integrator"] == "inghams"
    farms = s.get(f"{API}/farms").json()
    assert farms and all(f["integrator"] == "inghams" for f in farms)


def test_profile_no_apply_leaves_farms(user_a):
    s, _ = user_a
    r = s.put(f"{API}/profile", json={"name": "TEST Name", "business_name": "TEST Double B", "integrator": "other", "apply_to_farms": False})
    assert r.status_code == 200
    assert r.json()["integrator"] == "other"
    farms = s.get(f"{API}/farms").json()
    assert all(f["integrator"] == "inghams" for f in farms)


def test_profile_invalid_integrator(user_a):
    s, _ = user_a
    r = s.put(f"{API}/profile", json={"integrator": "steggles"})
    assert r.status_code == 422


def test_profile_case_insensitive(user_a):
    s, _ = user_a
    r = s.put(f"{API}/profile", json={"name": "TEST Name", "business_name": "TEST Double B", "integrator": " Baiada ", "apply_to_farms": True})
    assert r.status_code == 200 and r.json()["integrator"] == "baiada"
    assert all(f["integrator"] == "baiada" for f in s.get(f"{API}/farms").json())


def test_profile_requires_auth():
    assert requests.put(f"{API}/profile", json={"integrator": "baiada"}).status_code == 401
    assert requests.get(f"{API}/profile/background").status_code == 401
    assert requests.post(f"{API}/profile/background", files={"file": ("a.jpg", b"x", "image/jpeg")}).status_code == 401


def test_profile_does_not_affect_other_user(user_a, user_b):
    sb, _ = user_b
    fb = sb.post(f"{API}/farms", json={"name": "TEST_FB", "integrator": "baiada", "sheds": [{"label": "1"}]})
    assert fb.status_code == 200
    sa, _ = user_a
    sa.put(f"{API}/profile", json={"integrator": "inghams", "apply_to_farms": True})
    assert all(f["integrator"] == "baiada" for f in sb.get(f"{API}/farms").json())


# Background photo
def test_background_non_image(user_a):
    s, _ = user_a
    r = s.post(f"{API}/profile/background", files={"file": ("notes.txt", b"hello world", "text/plain")})
    assert r.status_code == 400


def test_background_user_b_none(user_b):
    s, _ = user_b
    assert s.get(f"{API}/profile/background").status_code == 404


def test_background_upload_get_delete(user_a, user_b):
    s, _ = user_a
    with open(IMG_JPG, "rb") as fh:
        r = s.post(f"{API}/profile/background", files={"file": ("farm.jpg", fh, "image/jpeg")})
    assert r.status_code == 200, r.text
    assert s.get(f"{API}/auth/me").json()["has_background"] is True
    g = s.get(f"{API}/profile/background")
    assert g.status_code == 200
    assert g.headers["content-type"].startswith("image/jpeg")
    assert g.content[:2] == b"\xff\xd8"
    # user B still cannot see anything
    sb, _ = user_b
    assert sb.get(f"{API}/profile/background").status_code == 404
    # replace
    with open(IMG_JPG2, "rb") as fh:
        r2 = s.post(f"{API}/profile/background", files={"file": ("farm2.jpg", fh, "image/jpeg")})
    assert r2.status_code == 200
    g2 = s.get(f"{API}/profile/background")
    assert g2.status_code == 200 and g2.content != g.content
    # delete
    d = s.delete(f"{API}/profile/background")
    assert d.status_code == 200
    assert s.get(f"{API}/auth/me").json()["has_background"] is False
    assert s.get(f"{API}/profile/background").status_code == 404


def test_background_png(user_b):
    from PIL import Image
    import io
    buf = io.BytesIO()
    Image.new("RGBA", (64, 32), (10, 200, 30, 128)).save(buf, "PNG")
    s, _ = user_b
    r = s.post(f"{API}/profile/background", files={"file": ("x.png", buf.getvalue(), "image/png")})
    assert r.status_code == 200, r.text
    g = s.get(f"{API}/profile/background")
    assert g.status_code == 200 and g.content[:2] == b"\xff\xd8"
    s.delete(f"{API}/profile/background")
