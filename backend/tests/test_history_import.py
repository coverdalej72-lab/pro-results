# Past batch (history) import tests: /api/history, /api/history/parse, analytics + overlay inclusion
import os
import uuid

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
IMG = "/app/tests/result_sheet_2601.png"

SHEET = {"name": "2601", "placement_date": "2026-03-20", "placed": 526815, "caught": 510544,
         "total_kg": 1567081, "feed_used": 2385180, "avg_age": 41.41, "first_catch": "2026-04-22",
         "last_catch": "2026-05-11", "card_morts": 26891, "morts7_pct": 0.924}


def _user():
    email = f"test_hist_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST_ Hist"})
    assert r.status_code == 200, r.text
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    farm = s.post(f"{API}/farms", json={"name": "TEST_DOUBLE B POOL", "integrator": "baiada",
                                         "sheds": [{"label": "1"}]}).json()
    return s, farm


@pytest.fixture(scope="module")
def ctx():
    s, farm = _user()
    s2, farm2 = _user()
    yield {"s": s, "farm": farm, "s2": s2, "farm2": farm2}
    for sess, f in ((s, farm), (s2, farm2)):
        sess.delete(f"{API}/farms/{f['id']}")


# Auth guards
def test_parse_requires_auth():
    with open(IMG, "rb") as fh:
        r = requests.post(f"{API}/history/parse", files={"file": ("s.png", fh, "image/png")})
    assert r.status_code == 401


def test_create_requires_auth():
    r = requests.post(f"{API}/history", json={"farm_id": "x", **SHEET})
    assert r.status_code == 401


# Ownership
def test_create_other_users_farm_404(ctx):
    r = ctx["s2"].post(f"{API}/history", json={"farm_id": ctx["farm"]["id"], **SHEET})
    assert r.status_code == 404


def test_create_validation_missing_required(ctx):
    body = {"farm_id": ctx["farm"]["id"], **SHEET}
    body.pop("feed_used")
    r = ctx["s"].post(f"{API}/history", json=body)
    assert r.status_code == 422


# Create + computed results match sheet 2601
def test_create_and_results(ctx):
    s = ctx["s"]
    r = s.post(f"{API}/history", json={"farm_id": ctx["farm"]["id"], **SHEET})
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["status"] == "closed" and b["name"] == "2601" and "summary" in b and "_id" not in b
    ctx["bid"] = b["id"]
    res = s.get(f"{API}/batches/{b['id']}/results").json()
    t = res["totals"]
    assert t["avg_weight"] == pytest.approx(3.069, abs=0.001)
    assert t["fcr"] == pytest.approx(1.522, abs=0.001)
    assert t["cfcr"] == pytest.approx(1.355, abs=0.001)
    assert t["cage"] == pytest.approx(33.04, abs=0.01)
    assert t["settled_morts"] == 16271
    assert t["settled_morts_pct"] == pytest.approx(3.09, abs=0.01)
    assert t["variance"] == 10620
    assert t["variance_pct"] == pytest.approx(2.016, abs=0.001)
    assert t["card_morts"] == 26891 and t["morts7_pct"] == 0.924
    assert t["first_catch"] == "2026-04-22" and t["last_catch"] == "2026-05-11"


def test_batch_list_contains_history(ctx):
    items = ctx["s"].get(f"{API}/batches").json()
    m = [b for b in items if b["id"] == ctx["bid"]]
    assert m and m[0]["status"] == "closed"
    assert m[0]["totals"]["fcr"] == pytest.approx(1.522, abs=0.001)


def test_analytics_history_contains(ctx):
    items = ctx["s"].get(f"{API}/analytics/history").json()
    m = [b for b in items if b["id"] == ctx["bid"]]
    assert m and m[0]["cfcr"] == pytest.approx(1.355, abs=0.001)


def test_overlay_contains_history(ctx):
    s = ctx["s"]
    nb = s.post(f"{API}/batches", json={"farm_id": ctx["farm"]["id"], "name": "TEST_live", "placement_date": "2026-06-01",
                                        "sheds": [{"label": "1", "birds_placed": 1000}]}).json()
    ov = s.get(f"{API}/analytics/overlay", params={"batch_id": nb["id"]}).json()
    ids = [o["id"] for o in ov]
    assert ctx["bid"] in ids and nb["id"] in ids
    h = [o for o in ov if o["id"] == ctx["bid"]][0]
    assert h["totals"]["fcr"] == pytest.approx(1.522, abs=0.001)
    ov2 = s.get(f"{API}/analytics/overlay", params={"batch_id": ctx["bid"]}).json()
    assert any(o["is_current"] and o["id"] == ctx["bid"] for o in ov2)
    s.delete(f"{API}/batches/{nb['id']}")


def test_other_user_cannot_read(ctx):
    assert ctx["s2"].get(f"{API}/batches/{ctx['bid']}/results").status_code == 404


def test_delete_history(ctx):
    s = ctx["s"]
    assert s.delete(f"{API}/batches/{ctx['bid']}").status_code == 200
    assert s.get(f"{API}/batches/{ctx['bid']}/results").status_code == 404


# AI parse (Gemini) of sheet 2601
def test_ai_parse_sheet(ctx):
    with open(IMG, "rb") as fh:
        r = ctx["s"].post(f"{API}/history/parse", files={"file": ("s.png", fh, "image/png")}, timeout=120)
    assert r.status_code == 200, r.text
    d = r.json()
    print(d)
    assert str(d.get("batch")) == "2601"
    assert d["placement_date"] == "2026-03-20"
    assert d["placed"] == 526815 and d["caught"] == 510544
    assert float(d["total_kg"]) == pytest.approx(1567081, abs=1)
    assert float(d["avg_age"]) == pytest.approx(41.41, abs=0.01)
    assert d["card_morts"] == 26891
    assert float(d["morts7_pct"]) == pytest.approx(0.924, abs=0.001)
    assert float(d["feed_used"]) == pytest.approx(2385180, abs=1)
    assert d.get("sheet_fcr") and d.get("sheet_cfcr")


def test_ai_parse_garbage(ctx):
    r = ctx["s"].post(f"{API}/history/parse", files={"file": ("x.png", b"notanimage", "image/png")}, timeout=120)
    assert r.status_code in (400, 422)
