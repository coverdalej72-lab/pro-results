# Regression: per-shed cards data (placed/done flags), auto morts on 'All caught' / closed batch, catches on multiple dates
import os
import uuid
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def s():
    sess = requests.Session()
    email = f"test_done_{uuid.uuid4().hex[:8]}@example.com"
    r = sess.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST_Done"})
    assert r.status_code in (200, 201), r.text
    tok = r.json().get("token")
    if tok:
        sess.headers["Authorization"] = f"Bearer {tok}"
    yield sess


@pytest.fixture(scope="module")
def fb(s):
    f = s.post(f"{API}/farms", json={"name": "TEST_DoneFarm", "sheds": [{"label": str(i)} for i in range(1, 5)]}).json()
    b = s.post(f"{API}/batches", json={"farm_id": f["id"], "name": "TEST_DoneB", "placement_date": "2026-01-01",
                                       "sheds": [{"label": "1", "birds_placed": 1000}, {"label": "2", "birds_placed": 1000},
                                                 {"label": "3", "birds_placed": 0}]}).json()
    s.post(f"{API}/batches/{b['id']}/daily", json={"date": "2026-01-05", "entries": [{"shed": "1", "morts": 10, "culls": 2}]})
    rows = [
        {"date": "2026-01-30", "shed": "1", "age": 29, "birds": 500, "total_kg": 1000},
        {"date": "2026-01-25", "shed": "1", "age": 24, "birds": 300, "total_kg": 450},
        {"date": "2026-01-30", "shed": "2", "age": 29, "birds": 900, "total_kg": 1800},
    ]
    r = s.post(f"{API}/batches/{b['id']}/catches", json={"rows": rows})
    assert r.status_code == 200 and r.json()["inserted"] == 3
    yield f, b
    s.delete(f"{API}/batches/{b['id']}")
    s.delete(f"{API}/farms/{f['id']}")


def res(s, b):
    return s.get(f"{API}/batches/{b['id']}/results").json()


def put(s, f, b, sheds, status="active"):
    r = s.put(f"{API}/batches/{b['id']}", json={"farm_id": f["id"], "name": "TEST_DoneB", "placement_date": "2026-01-01",
                                                "sheds": sheds, "status": status})
    assert r.status_code == 200, r.text
    return r.json()


class TestSheds:
    def test_all_farm_sheds_present(self, s, fb):
        d = res(s, fb[1])
        assert [x["label"] for x in d["sheds"]] == ["1", "2", "3", "4"]
        by = {x["label"]: x for x in d["sheds"]}
        assert by["1"]["morts"] == 12 and by["1"]["caught"] == 800 and by["1"]["remaining"] == 188
        assert by["1"]["morts_auto"] is False
        assert by["3"]["remaining"] is None and by["4"]["remaining"] is None

    def test_catches_sorted_dates(self, s, fb):
        d = res(s, fb[1])
        dates = [c["date"] for c in d["catches"]]
        assert dates == sorted(dates) and set(dates) == {"2026-01-25", "2026-01-30"}

    def test_done_auto_morts(self, s, fb):
        f, b = fb
        out = put(s, f, b, [{"label": "1", "birds_placed": 1000, "done": True}, {"label": "2", "birds_placed": 1000},
                            {"label": "3", "birds_placed": 0, "done": True}, {"label": "4", "birds_placed": 0}])
        assert out["sheds"][0]["done"] is True
        d = res(s, b)
        by = {x["label"]: x for x in d["sheds"]}
        assert by["1"]["morts_auto"] is True and by["1"]["morts"] == 200 and by["1"]["remaining"] == 0
        assert by["1"]["liveability_pct"] == 80.0 and by["1"]["morts_logged"] == 12
        assert by["2"]["morts_auto"] is False and by["2"]["morts"] == 0
        assert by["3"]["morts_auto"] is False  # placed 0 -> no auto
        assert d["totals"]["morts"] == 200 and d["totals"]["placed"] == 2000

    def test_undone_reverts(self, s, fb):
        f, b = fb
        put(s, f, b, [{"label": "1", "birds_placed": 1000, "done": False}, {"label": "2", "birds_placed": 1000}])
        by = {x["label"]: x for x in res(s, b)["sheds"]}
        assert by["1"]["morts_auto"] is False and by["1"]["morts"] == 12

    def test_closed_all_auto(self, s, fb):
        f, b = fb
        put(s, f, b, [{"label": "1", "birds_placed": 1000}, {"label": "2", "birds_placed": 1000}], status="closed")
        d = res(s, b)
        by = {x["label"]: x for x in d["sheds"]}
        assert by["1"]["morts"] == 200 and by["2"]["morts"] == 100 and by["2"]["morts_auto"] is True
        assert d["totals"]["morts"] == 300 and d["totals"]["remaining"] == 0
        put(s, f, b, [{"label": "1", "birds_placed": 1000}, {"label": "2", "birds_placed": 1000}], status="active")
