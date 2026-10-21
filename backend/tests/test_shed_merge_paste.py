# Regression: batch shed merge after farm shed-count edit + one-cell-per-line catch paste parsing
import os
import uuid
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"

PASTE = ("GROWER\nSHED #\nAGE\nBIRD #\nESTIMATE\nACTUAL\nTOTAL KG\nDouble B\n1\n31\n8736\n1.93\n1.93\n16867\n"
         "Double B\n2\n31\n8736\n1.90\n1.84\n16050")


@pytest.fixture(scope="module")
def s():
    sess = requests.Session()
    email = f"test_shed_{uuid.uuid4().hex[:8]}@example.com"
    r = sess.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST_ShedUser"})
    assert r.status_code in (200, 201), r.text
    tok = r.json().get("token")
    if tok:
        sess.headers["Authorization"] = f"Bearer {tok}"
    yield sess


@pytest.fixture(scope="module")
def farm_batch(s):
    f = s.post(f"{API}/farms", json={"name": "TEST_Farm1Shed", "sheds": [{"label": "1"}]}).json()
    b = s.post(f"{API}/batches", json={"farm_id": f["id"], "name": "TEST_B1", "placement_date": "2026-01-01",
                                       "sheds": [{"label": "1", "birds_placed": 9000}]}).json()
    upd = s.put(f"{API}/farms/{f['id']}", json={"name": "TEST_Farm1Shed",
                                                 "sheds": [{"label": str(i)} for i in range(1, 13)]})
    assert upd.status_code == 200
    yield f, b
    s.delete(f"{API}/batches/{b['id']}")
    s.delete(f"{API}/farms/{f['id']}")


class TestShedMerge:
    def test_results_show_12_sheds(self, s, farm_batch):
        _, b = farm_batch
        d = s.get(f"{API}/batches/{b['id']}/results").json()
        labels = [x["label"] for x in d["sheds"]]
        assert labels == [str(i) for i in range(1, 13)]
        assert d["sheds"][0]["placed"] == 9000
        assert len(d["batch"]["sheds"]) == 12

    def test_update_batch_persists_12(self, s, farm_batch):
        f, b = farm_batch
        sheds = [{"label": str(i), "birds_placed": 8736} for i in range(1, 13)]
        r = s.put(f"{API}/batches/{b['id']}", json={"farm_id": f["id"], "name": "TEST_B1",
                                                    "placement_date": "2026-01-01", "sheds": sheds})
        assert r.status_code == 200 and len(r.json()["sheds"]) == 12
        d = s.get(f"{API}/batches/{b['id']}/results").json()
        assert d["totals"]["placed"] == 8736 * 12


class TestPasteParse:
    def test_one_cell_per_line(self, s):
        d = s.post(f"{API}/catches/parse-text", json={"text": PASTE}).json()
        assert len(d["rows"]) == 2
        r1, r2 = d["rows"]
        assert (r1["shed"], r1["birds"], r1["total_kg"], r1["grower"]) == ("1", 8736, 16867.0, "Double B")
        assert (r2["shed"], r2["birds"], r2["total_kg"], r2["estimate"], r2["actual"]) == ("2", 8736, 16050.0, 1.90, 1.84)

    def test_no_rows(self, s):
        d = s.post(f"{API}/catches/parse-text", json={"text": "hello there nothing here"}).json()
        assert d["rows"] == []


class TestCatchesResults:
    def test_save_catches_and_extra_shed(self, s, farm_batch):
        _, b = farm_batch
        rows = s.post(f"{API}/catches/parse-text", json={"text": PASTE}).json()["rows"]
        rows = [{**r, "date": "2026-01-20"} for r in rows]
        rows.append({"date": "2026-01-20", "shed": "13", "age": 31, "birds": 100, "estimate": 2.0, "actual": 2.0, "total_kg": 200})
        r = s.post(f"{API}/batches/{b['id']}/catches", json={"rows": rows})
        assert r.json()["inserted"] == 3
        d = s.get(f"{API}/batches/{b['id']}/results").json()
        by = {x["label"]: x for x in d["sheds"]}
        assert abs(by["1"]["avg_weight"] - 1.931) < 0.001
        assert abs(by["2"]["avg_weight"] - 1.837) < 0.001
        assert "13" in by and by["13"]["caught"] == 100 and by["13"]["placed"] == 0
        assert len(d["sheds"]) == 13
