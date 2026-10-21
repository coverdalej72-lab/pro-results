# Iteration 9: validation fixes for history import, batch dates, overlay robustness, summary batch write guards
import os
import uuid

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"

SHEET = {"name": "2601", "placement_date": "2026-03-20", "placed": 526815, "caught": 510544,
         "total_kg": 1567081, "feed_used": 2385180, "avg_age": 41.41, "first_catch": "2026-04-22",
         "last_catch": "2026-05-11", "card_morts": 26891, "morts7_pct": 0.924}


@pytest.fixture(scope="module")
def ctx():
    email = f"test_hv_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST_ HV"})
    assert r.status_code == 200, r.text
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    farm = s.post(f"{API}/farms", json={"name": "TEST_HV FARM", "integrator": "baiada", "sheds": [{"label": "1"}]}).json()
    c = {"s": s, "farm": farm}
    yield c
    s.delete(f"{API}/farms/{farm['id']}")


def body(ctx, **kw):
    return {"farm_id": ctx["farm"]["id"], **SHEET, **kw}


# History date validation
@pytest.mark.parametrize("field,val", [
    ("placement_date", "garbage"), ("placement_date", "20/03/2026"), ("placement_date", ""),
    ("first_catch", "garbage"), ("last_catch", "22/04/2026"), ("first_catch", "2026-13-01"),
])
def test_history_bad_dates_422(ctx, field, val):
    r = ctx["s"].post(f"{API}/history", json=body(ctx, **{field: val}))
    assert r.status_code == 422, (field, val, r.status_code, r.text)


@pytest.mark.parametrize("kw", [
    {"caught": 600000}, {"placed": 0}, {"placed": -5}, {"total_kg": 0}, {"total_kg": -1},
    {"feed_used": 0}, {"feed_used": -10}, {"caught": 0},
])
def test_history_bad_numbers_422(ctx, kw):
    r = ctx["s"].post(f"{API}/history", json=body(ctx, **kw))
    assert r.status_code == 422, (kw, r.status_code, r.text)


def test_history_valid_and_results(ctx):
    s = ctx["s"]
    r = s.post(f"{API}/history", json=body(ctx))
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["placement_date"] == "2026-03-20" and "_id" not in b
    ctx["hid"] = b["id"]
    t = s.get(f"{API}/batches/{b['id']}/results").json()["totals"]
    assert t["fcr"] == pytest.approx(1.522, abs=0.001)
    assert t["cfcr"] == pytest.approx(1.355, abs=0.001)
    assert t["cage"] == pytest.approx(33.04, abs=0.01)


def test_history_optional_dates_blank_ok(ctx):
    r = ctx["s"].post(f"{API}/history", json=body(ctx, name="TEST_blank", first_catch="", last_catch=None))
    assert r.status_code == 200, r.text
    assert r.json()["summary"]["first_catch"] is None
    ctx["s"].delete(f"{API}/batches/{r.json()['id']}")


# Batch create/update date validation
def test_batch_create_bad_date_422(ctx):
    for v in ("garbage", "20/03/2026", ""):
        r = ctx["s"].post(f"{API}/batches", json={"farm_id": ctx["farm"]["id"], "name": "TEST_b", "placement_date": v})
        assert r.status_code == 422, (v, r.text)


def test_batch_create_and_put_date(ctx):
    s = ctx["s"]
    r = s.post(f"{API}/batches", json={"farm_id": ctx["farm"]["id"], "name": "TEST_live", "placement_date": "2026-06-01",
                                       "sheds": [{"label": "1", "birds_placed": 1000}]})
    assert r.status_code == 200, r.text
    ctx["lid"] = r.json()["id"]
    bad = s.put(f"{API}/batches/{ctx['lid']}", json={"farm_id": ctx["farm"]["id"], "name": "TEST_live", "placement_date": "garbage"})
    assert bad.status_code == 422
    ok = s.put(f"{API}/batches/{ctx['lid']}", json={"farm_id": ctx["farm"]["id"], "name": "TEST_live2", "placement_date": "2026-06-02",
                                                    "sheds": [{"label": "1", "birds_placed": 1000}]})
    assert ok.status_code == 200 and ok.json()["placement_date"] == "2026-06-02"


# Overlay tolerant of legacy bad dates (inserted directly in Mongo)
def test_overlay_tolerates_bad_legacy_date(ctx):
    from pymongo import MongoClient
    from dotenv import dotenv_values
    env = dotenv_values("/app/backend/.env")
    db = MongoClient(env["MONGO_URL"])[env["DB_NAME"]]
    me = ctx["s"].get(f"{API}/auth/me").json()
    uid = me.get("id") or me.get("user", {}).get("id")
    bid = f"TEST_bad_{uuid.uuid4().hex[:6]}"
    db.batches.insert_one({"id": bid, "user_id": uid, "farm_id": ctx["farm"]["id"], "name": "TEST_bad", "placement_date": "garbage",
                           "sheds": [], "status": "active", "closing_feed_kg": 0})
    db.daily_logs.insert_one({"batch_id": ctx["lid"], "user_id": uid, "date": "bad-date", "shed": "1", "morts": 2, "culls": 0})
    try:
        r = ctx["s"].get(f"{API}/analytics/overlay")
        assert r.status_code == 200, r.text
        r2 = ctx["s"].get(f"{API}/analytics/overlay", params={"batch_id": ctx["lid"]})
        assert r2.status_code == 200, r2.text
        ids = [o["id"] for o in r2.json()]
        assert ctx["lid"] in ids and ctx["hid"] in ids
        r3 = ctx["s"].get(f"{API}/analytics/overlay", params={"batch_id": bid})
        assert r3.status_code == 200, r3.text
        assert ctx["s"].get(f"{API}/batches/{bid}/results").status_code == 200
        assert ctx["s"].get(f"{API}/batches").status_code == 200
    finally:
        db.batches.delete_one({"id": bid})
        db.daily_logs.delete_many({"batch_id": ctx["lid"], "date": "bad-date"})


# Summary batch write guards
def test_summary_batch_rejects_writes(ctx):
    s, hid = ctx["s"], ctx["hid"]
    r1 = s.post(f"{API}/batches/{hid}/daily", json={"date": "2026-03-21", "entries": [{"shed": "1", "morts": 5}]})
    r2 = s.post(f"{API}/batches/{hid}/feed", json={"date": "2026-03-21", "kg": 1000})
    r3 = s.post(f"{API}/batches/{hid}/catches", json={"rows": [{"date": "2026-04-22", "shed": "1", "birds": 10, "total_kg": 30}]})
    for r in (r1, r2, r3):
        assert r.status_code == 400, r.text
        assert "imported" in r.json().get("detail", "").lower()


def test_live_batch_accepts_writes(ctx):
    s, lid = ctx["s"], ctx["lid"]
    assert s.post(f"{API}/batches/{lid}/daily", json={"date": "2026-06-03", "entries": [{"shed": "1", "morts": 5}]}).status_code == 200
    assert s.post(f"{API}/batches/{lid}/feed", json={"date": "2026-06-03", "kg": 1000}).status_code == 200


def test_write_to_missing_batch_not_500(ctx):
    r = ctx["s"].post(f"{API}/batches/nonexistent-id/daily", json={"date": "2026-06-03", "entries": []})
    assert r.status_code == 404, (r.status_code, r.text)


def test_overlay_mort_empty_for_summary(ctx):
    ov = ctx["s"].get(f"{API}/analytics/overlay", params={"batch_id": ctx["lid"]}).json()
    h = [o for o in ov if o["id"] == ctx["hid"]][0]
    assert h["mort"] == [] and h["weight"] == [] and h["totals"]["fcr"] == pytest.approx(1.522, abs=0.001)


# Ownership regression: another user must not PUT/DELETE/write someone else's batch
def test_cross_user_batch_access_404(ctx):
    email = f"test_hv2_{uuid.uuid4().hex[:8]}@example.com"
    tok = requests.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST_ HV2"}).json()["token"]
    s2 = requests.Session()
    s2.headers["Authorization"] = f"Bearer {tok}"
    f2 = s2.post(f"{API}/farms", json={"name": "TEST_HV2", "integrator": "baiada", "sheds": [{"label": "1"}]}).json()
    lid = ctx["lid"]
    try:
        assert s2.get(f"{API}/batches/{lid}/results").status_code == 404
        assert s2.put(f"{API}/batches/{lid}", json={"farm_id": f2["id"], "name": "HACK", "placement_date": "2026-01-01"}).status_code == 404
        assert s2.delete(f"{API}/batches/{lid}").status_code == 404
        assert s2.post(f"{API}/batches/{lid}/feed", json={"date": "2026-06-03", "kg": 1}).status_code == 404
        assert ctx["s"].get(f"{API}/batches/{lid}/results").json()["batch"]["name"] == "TEST_live2"
    finally:
        s2.delete(f"{API}/farms/{f2['id']}")
