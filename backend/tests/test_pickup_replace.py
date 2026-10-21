# Iteration 14: pickup import REPLACES all catches (wrong dates + exact dupes removed, estimates carried), validation, no-rows 400
import os
import uuid
from pathlib import Path

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
PICKUP = Path("/app/tests/pickup.pdf")


@pytest.fixture(scope="module")
def ctx():
    email = f"test_it14_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST_ it14"})
    assert r.status_code == 200, r.text
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    farm = s.post(f"{API}/farms", json={"name": "TEST_ it14 farm", "integrator": "Baiada",
                                         "sheds": [{"label": str(i), "area_m2": 2000} for i in range(1, 13)]}).json()
    b = s.post(f"{API}/batches", json={"farm_id": farm["id"], "name": "TEST_2604", "placement_date": "2026-09-07",
                                        "sheds": [{"label": str(i), "birds_placed": 20000} for i in range(1, 13)]}).json()
    with open(PICKUP, "rb") as f:
        parsed = s.post(f"{API}/mtech/parse", files={"file": ("pickup.pdf", f, "application/pdf")}).json()
    c = {"s": s, "farm": farm, "b": b, "rows": parsed["rows"], "parsed": parsed}
    yield c
    s.delete(f"{API}/batches/{b['id']}")
    s.delete(f"{API}/farms/{farm['id']}")


def results(s, bid):
    r = s.get(f"{API}/batches/{bid}/results")
    assert r.status_code == 200, r.text
    return r.json()


def test_parsed_pickup(ctx):
    rows = ctx["rows"]
    assert ctx["parsed"]["type"] == "pickup"
    assert len(rows) == 30
    assert sum(r["birds"] for r in rows) == 225624
    assert round(sum(r["total_kg"] for r in rows)) == 532204


def test_post_catch_empty_date_422(ctx):
    s, bid = ctx["s"], ctx["b"]["id"]
    r = s.post(f"{API}/batches/{bid}/catches", json={"rows": [{"date": "", "shed": "1", "birds": 10, "total_kg": 20}]})
    assert r.status_code == 422, r.text
    assert results(ctx["s"], bid)["catches"] == []


def test_pickup_empty_date_422(ctx):
    s, bid = ctx["s"], ctx["b"]["id"]
    r = s.post(f"{API}/batches/{bid}/mtech", json={"type": "pickup", "entity": "2604",
                                                  "rows": [{"date": "", "shed": "1", "birds": 111, "total_kg": 222}]})
    assert r.status_code == 422, r.text


def test_paste_wrong_dates_and_dupes(ctx):
    s, bid, rows = ctx["s"], ctx["b"]["id"], ctx["rows"]
    pick = rows[:4]
    paste = []
    for i, p in enumerate(pick):
        row = {"date": "2026-01-15", "shed": p["shed"], "age": 1, "birds": p["birds"], "total_kg": p["total_kg"],
               "estimate": 2.9 + i / 100}
        paste += [row, dict(row)]  # exact duplicate pair
    paste.append({"date": "2026-01-15", "shed": "9", "birds": 1234, "total_kg": 4321, "estimate": 3.1})  # stray row
    r = s.post(f"{API}/batches/{bid}/catches", json={"rows": paste})
    assert r.status_code == 200, r.text
    ctx["n_pasted"] = len(results(s, bid)["catches"])
    ctx["pick"] = pick
    assert ctx["n_pasted"] >= 5


def test_pickup_wrong_entity_400_untouched(ctx):
    s, bid = ctx["s"], ctx["b"]["id"]
    before = results(s, bid)["catches"]
    r = s.post(f"{API}/batches/{bid}/mtech", json={"type": "pickup", "entity": "9999",
                                                  "rows": [dict(x, entity="2604") for x in ctx["rows"]]})
    assert r.status_code == 400, r.text
    after = results(s, bid)["catches"]
    assert sorted(c["id"] for c in after) == sorted(c["id"] for c in before)


def test_pickup_replaces_all(ctx):
    s, bid, rows = ctx["s"], ctx["b"]["id"], ctx["rows"]
    r = s.post(f"{API}/batches/{bid}/mtech", json={"type": "pickup", "entity": "2604", "rows": rows})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["inserted"] == 30 and d["replaced"] == ctx["n_pasted"] and d["kept_estimates"] == 4, d
    res = results(s, bid)
    cs = res["catches"]
    assert len(cs) == 30
    assert sum(c["birds"] for c in cs) == 225624
    assert round(sum(c["total_kg"] for c in cs)) == 532204
    assert not any(c["date"] == "2026-01-15" for c in cs)
    assert not any(c["birds"] == 1234 for c in cs)
    assert len({(c["date"], str(c["shed"]), c["birds"]) for c in cs}) == 30
    for i, p in enumerate(ctx["pick"]):
        m = [c for c in cs if str(c["shed"]) == str(p["shed"]) and c["birds"] == p["birds"]]
        assert len(m) == 1
        assert m[0]["date"] == p["date"]
        assert abs(m[0]["estimate"] - (2.9 + i / 100)) < 1e-6
    assert all(c.get("source") == "mtech" for c in cs)


def test_reimport_same_30(ctx):
    s, bid = ctx["s"], ctx["b"]["id"]
    r = s.post(f"{API}/batches/{bid}/mtech", json={"type": "pickup", "entity": "2604", "rows": ctx["rows"]})
    assert r.status_code == 200
    d = r.json()
    assert d["inserted"] == 30 and d["replaced"] == 30 and d["kept_estimates"] == 4, d
    cs = results(s, bid)["catches"]
    assert len(cs) == 30
    assert sum(c["birds"] for c in cs) == 225624
