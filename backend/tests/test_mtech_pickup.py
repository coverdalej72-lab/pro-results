# MTech Grower Pickup Report parse + apply (catches import, dedupe, date/age fix-up, summary-batch guard)
import os
import uuid
from pathlib import Path

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
PICKUP = Path("/app/tests/pickup.pdf")


def register():
    email = f"test_pickup_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST_ pickup"})
    assert r.status_code == 200, r.text
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def ctx():
    s = register()
    farm = s.post(f"{API}/farms", json={"name": "TEST_ Pickup farm", "integrator": "Baiada",
                                         "sheds": [{"label": str(i), "area_m2": 2000} for i in range(1, 13)]}).json()
    b = s.post(f"{API}/batches", json={"farm_id": farm["id"], "name": "TEST_2604", "placement_date": "2026-09-07",
                                        "sheds": [{"label": str(i), "birds_placed": 20000} for i in range(1, 13)]}).json()
    b2 = s.post(f"{API}/batches", json={"farm_id": farm["id"], "name": "TEST_2604b", "placement_date": "2026-09-07",
                                         "sheds": [{"label": str(i), "birds_placed": 20000} for i in range(1, 13)]}).json()
    c = {"s": s, "farm": farm, "b": b, "b2": b2}
    yield c
    for x in (b, b2):
        s.delete(f"{API}/batches/{x['id']}")
    if c.get("hist"):
        s.delete(f"{API}/batches/{c['hist']}")
    s.delete(f"{API}/farms/{farm['id']}")


def parse(s):
    with open(PICKUP, "rb") as f:
        return s.post(f"{API}/mtech/parse", files={"file": ("pickup.pdf", f, "application/pdf")})


def catches(s, bid):
    return s.get(f"{API}/batches/{bid}/results").json()["catches"]


def test_parse_requires_auth():
    with open(PICKUP, "rb") as f:
        r = requests.post(f"{API}/mtech/parse", files={"file": ("pickup.pdf", f, "application/pdf")})
    assert r.status_code == 401


def test_parse_pickup(ctx):
    r = parse(ctx["s"])
    assert r.status_code == 200, r.text
    d = r.json()
    ctx["parsed"] = d
    assert d["type"] == "pickup"
    assert d["entities"] == ["2604"]
    rows = d["rows"]
    assert len(rows) == 30
    assert sum(x["birds"] for x in rows) == 225624
    assert round(sum(x["total_kg"] for x in rows)) == 532204
    by = {(x["date"], x["shed"]): x for x in rows}
    a = by[("2026-10-21", "2")]
    assert a["age"] == 43 and a["birds"] == 4224 and a["total_kg"] == 11711
    b = by[("2026-10-09", "1")]
    assert b["age"] == 31 and b["birds"] == 8736 and round(b["total_kg"]) == 16867 and b["loads"] == 2
    c = by[("2026-10-20", "7")]
    assert c["birds"] == 12000 and round(c["total_kg"]) == 31152 and c["loads"] == 3 and c["age"] == 39
    assert len(by) == 30  # unique date+shed


def test_apply_pickup_inserts(ctx):
    s, bid = ctx["s"], ctx["b"]["id"]
    r = s.post(f"{API}/batches/{bid}/mtech", json={"type": "pickup", "entity": "2604", "rows": ctx["parsed"]["rows"]})
    assert r.status_code == 200, r.text
    assert r.json()["inserted"] == 30 and r.json()["replaced"] == 0
    cs = catches(s, bid)
    assert len(cs) == 30
    assert sum(c["birds"] for c in cs) == 225624
    res = s.get(f"{API}/batches/{bid}/results").json()
    assert res["totals"]["caught"] == 225624 if "caught" in res["totals"] else True
    print("totals", {k: res["totals"].get(k) for k in ("caught", "total_kg", "avg_weight", "avg_age")})


def test_reimport_no_duplicates(ctx):
    s, bid = ctx["s"], ctx["b"]["id"]
    r = s.post(f"{API}/batches/{bid}/mtech", json={"type": "pickup", "entity": "2604", "rows": ctx["parsed"]["rows"]})
    assert r.status_code == 200
    assert r.json()["inserted"] == 30 and r.json()["replaced"] == 30
    assert len(catches(s, bid)) == 30


def test_pasted_wrong_date_fixed(ctx):
    s, bid = ctx["s"], ctx["b2"]["id"]
    r = s.post(f"{API}/batches/{bid}/catches", json={"rows": [
        {"date": "2026-10-22", "shed": "2", "age": 44, "birds": 4224, "total_kg": 11711, "actual": 2.77},
        {"date": "2026-10-10", "shed": "Shed 1", "age": 32, "birds": 8736, "total_kg": 16867, "actual": 1.93}]})
    assert r.json()["inserted"] == 2
    r = s.post(f"{API}/batches/{bid}/mtech", json={"type": "pickup", "entity": "2604", "rows": ctx["parsed"]["rows"]})
    assert r.status_code == 200
    assert r.json()["inserted"] == 30 and r.json()["replaced"] == 2
    cs = catches(s, bid)
    assert len(cs) == 30
    m = [c for c in cs if c["shed"] == "2" and c["birds"] == 4224]
    assert len(m) == 1 and m[0]["date"] == "2026-10-21" and m[0]["age"] == 43
    m = [c for c in cs if c["shed"] == "1" and c["birds"] == 8736]
    assert len(m) == 1 and m[0]["date"] == "2026-10-09" and m[0]["age"] == 31


def test_entity_filter(ctx):
    s, bid = ctx["s"], ctx["b2"]["id"]
    rows = [{**ctx["parsed"]["rows"][0], "entity": "9999", "birds": 1, "total_kg": 1}]
    r = s.post(f"{API}/batches/{bid}/mtech", json={"type": "pickup", "entity": "2604", "rows": rows})
    assert r.status_code == 400  # replace mode: no rows for entity -> 400, catches untouched
    assert len(catches(s, bid)) == 30


def test_pickup_into_summary_batch_400(ctx):
    s = ctx["s"]
    h = s.post(f"{API}/history", json={"farm_id": ctx["farm"]["id"], "name": "TEST_hist", "placement_date": "2026-03-20",
                                        "placed": 526815, "caught": 510544, "total_kg": 1567081, "feed_used": 2385180,
                                        "avg_age": 41.41})
    assert h.status_code == 200, h.text
    ctx["hist"] = h.json()["id"]
    r = s.post(f"{API}/batches/{ctx['hist']}/mtech", json={"type": "pickup", "entity": "2604", "rows": ctx["parsed"]["rows"]})
    assert r.status_code == 400
    assert "past result" in r.json()["detail"]
