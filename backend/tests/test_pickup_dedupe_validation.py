# Iteration 13: pickup import corrects pasted catches (date/age/source), no dupes, row validation 422, integrator lowercase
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
    email = f"test_it13_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST_ it13"})
    assert r.status_code == 200, r.text
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    farm = s.post(f"{API}/farms", json={"name": "TEST_ it13 farm", "integrator": "Baiada",
                                         "sheds": [{"label": str(i), "area_m2": 2000} for i in range(1, 13)]}).json()
    b = s.post(f"{API}/batches", json={"farm_id": farm["id"], "name": "TEST_2604", "placement_date": "2026-09-07",
                                        "sheds": [{"label": str(i), "birds_placed": 20000} for i in range(1, 13)]}).json()
    with open(PICKUP, "rb") as f:
        parsed = s.post(f"{API}/mtech/parse", files={"file": ("pickup.pdf", f, "application/pdf")}).json()
    c = {"s": s, "farm": farm, "b": b, "rows": parsed["rows"]}
    yield c
    s.delete(f"{API}/batches/{b['id']}")
    s.delete(f"{API}/farms/{farm['id']}")


def catches(s, bid):
    return s.get(f"{API}/batches/{bid}/results").json()["catches"]


def test_integrator_lowercased_on_create(ctx):
    assert ctx["farm"]["integrator"] == "baiada"
    farms = ctx["s"].get(f"{API}/farms").json()
    f = next(x for x in farms if x["id"] == ctx["farm"]["id"])
    assert f["integrator"] == "baiada"


def test_integrator_lowercased_on_update(ctx):
    s, f = ctx["s"], ctx["farm"]
    r = s.put(f"{API}/farms/{f['id']}", json={"name": f["name"], "integrator": "  INGHAMS ",
                                               "sheds": [{"label": str(i), "area_m2": 2000} for i in range(1, 13)]})
    assert r.status_code == 200, r.text
    farms = s.get(f"{API}/farms").json()
    assert next(x for x in farms if x["id"] == f["id"])["integrator"] == "inghams"
    s.put(f"{API}/farms/{f['id']}", json={"name": f["name"], "integrator": "BAIADA",
                                         "sheds": [{"label": str(i), "area_m2": 2000} for i in range(1, 13)]})


def test_paste_then_pickup_corrects_no_dupes(ctx):
    s, bid, rows = ctx["s"], ctx["b"]["id"], ctx["rows"]
    # paste 3 catches with wrong date/age (pasted = 1 day later, age +1)
    pick = [r for r in rows if (r["date"], r["shed"]) in {("2026-10-21", "2"), ("2026-10-09", "1"), ("2026-10-20", "7")}]
    assert len(pick) == 3
    paste = [{"date": "2026-10-%02d" % (int(r["date"][-2:]) + 1), "shed": r["shed"], "age": r["age"] + 1,
              "birds": r["birds"], "total_kg": r["total_kg"], "actual": 2.5} for r in pick]
    r = s.post(f"{API}/batches/{bid}/catches", json={"rows": paste})
    assert r.status_code == 200, r.text
    assert len(catches(s, bid)) == 3
    r = s.post(f"{API}/batches/{bid}/mtech", json={"type": "pickup", "entity": "2604", "rows": rows})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["inserted"] == 30 and d["replaced"] == 3, d
    cs = catches(s, bid)
    assert len(cs) == 30
    keys = {(c["date"], str(c["shed"])) for c in cs}
    assert len(keys) == 30
    for p in pick:
        m = [c for c in cs if str(c["shed"]) == p["shed"] and c["birds"] == p["birds"]]
        assert len(m) == 1
        assert m[0]["date"] == p["date"] and m[0]["age"] == p["age"]
        assert m[0].get("source") == "mtech", m[0]
    assert all(c.get("source") == "mtech" for c in cs)


def test_reimport_zero_new(ctx):
    s, bid = ctx["s"], ctx["b"]["id"]
    r = s.post(f"{API}/batches/{bid}/mtech", json={"type": "pickup", "entity": "2604", "rows": ctx["rows"]})
    assert r.status_code == 200
    assert r.json()["inserted"] == 30 and r.json()["replaced"] == 30
    assert len(catches(s, bid)) == 30


@pytest.mark.parametrize("row", [
    {"date": "2026-10-01", "shed": "1", "total_kg": 100},
    {"date": "2026-10-01", "shed": "1", "birds": 100},
    {"date": "not-a-date", "shed": "1", "birds": 100, "total_kg": 200},
    {"shed": "1", "birds": 100, "total_kg": 200},
    {"date": "2026-10-01", "shed": "1", "birds": 0, "total_kg": 200},
    {"date": "2026-10-01", "shed": "1", "birds": "abc", "total_kg": 200},
])
def test_malformed_row_422(ctx, row):
    r = ctx["s"].post(f"{API}/batches/{ctx['b']['id']}/mtech", json={"type": "pickup", "entity": "2604", "rows": [row]})
    assert r.status_code == 422, (r.status_code, r.text)


def test_empty_date_row(ctx):
    # empty string date: should be rejected rather than stored as null date
    s, bid = ctx["s"], ctx["b"]["id"]
    r = s.post(f"{API}/batches/{bid}/mtech", json={"type": "pickup", "entity": "2604",
                                                  "rows": [{"date": "", "shed": "1", "birds": 111, "total_kg": 222}]})
    cs = catches(s, bid)
    bad = [c for c in cs if c["birds"] == 111]
    for c in bad:
        s.delete(f"{API}/batches/{bid}/catches/{c['id']}")
    assert r.status_code in (400, 422), (r.status_code, r.text, bad)
