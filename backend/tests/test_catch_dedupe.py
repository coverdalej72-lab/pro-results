# Regression: POST /api/batches/{id}/catches dedupe on shed+birds+total_kg (date ignored), within-request dedupe
import os
import uuid
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"

R1 = {"date": "2026-01-20", "grower": "Double B", "shed": "1", "age": 31, "birds": 8736, "estimate": 1.93, "actual": 1.93, "total_kg": 16867}
R2 = {"date": "2026-01-20", "grower": "Double B", "shed": "2", "age": 31, "birds": 8736, "estimate": 1.90, "actual": 1.84, "total_kg": 16050}


@pytest.fixture(scope="module")
def s():
    sess = requests.Session()
    email = f"test_dedupe_{uuid.uuid4().hex[:8]}@example.com"
    r = sess.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST_Dedupe"})
    assert r.status_code in (200, 201), r.text
    sess.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return sess


@pytest.fixture(scope="module")
def batch(s):
    f = s.post(f"{API}/farms", json={"name": "TEST_DedupeFarm", "sheds": [{"label": "1"}, {"label": "2"}]}).json()
    b = s.post(f"{API}/batches", json={"farm_id": f["id"], "name": "TEST_DB1", "placement_date": "2026-01-01",
                                       "sheds": [{"label": "1", "birds_placed": 20000}, {"label": "2", "birds_placed": 20000}]}).json()
    yield b
    s.delete(f"{API}/batches/{b['id']}")
    s.delete(f"{API}/farms/{f['id']}")


def catches(s, bid):
    return s.get(f"{API}/batches/{bid}/results").json()["catches"]


class TestDedupe:
    def test_first_insert(self, s, batch):
        r = s.post(f"{API}/batches/{batch['id']}/catches", json={"rows": [R1, R2]})
        assert r.status_code == 200
        assert r.json() == {"inserted": 2, "skipped": 0}
        assert len(catches(s, batch["id"])) == 2

    def test_same_paste_again_skipped(self, s, batch):
        r = s.post(f"{API}/batches/{batch['id']}/catches", json={"rows": [R1, R2]})
        assert r.json() == {"inserted": 0, "skipped": 2}
        assert len(catches(s, batch["id"])) == 2

    def test_date_ignored(self, s, batch):
        r = s.post(f"{API}/batches/{batch['id']}/catches", json={"rows": [{**R1, "date": "2026-01-25"}]})
        assert r.json() == {"inserted": 0, "skipped": 1}

    def test_shed_normalised(self, s, batch):
        r = s.post(f"{API}/batches/{batch['id']}/catches", json={"rows": [{**R1, "shed": "Shed #1"}, {**R2, "shed": " 2 "}]})
        assert r.json() == {"inserted": 0, "skipped": 2}

    def test_float_kg_match(self, s, batch):
        r = s.post(f"{API}/batches/{batch['id']}/catches", json={"rows": [{**R1, "total_kg": 16867.0}]})
        assert r.json()["skipped"] == 1

    def test_mixed(self, s, batch):
        new = {**R1, "birds": 4000, "total_kg": 7800}
        r = s.post(f"{API}/batches/{batch['id']}/catches", json={"rows": [R1, new]})
        assert r.json() == {"inserted": 1, "skipped": 1}
        c = catches(s, batch["id"])
        assert len(c) == 3
        assert any(x["birds"] == 4000 and x["total_kg"] == 7800 for x in c)

    def test_different_load_same_shed_saves(self, s, batch):
        r = s.post(f"{API}/batches/{batch['id']}/catches", json={"rows": [{**R2, "birds": 5000, "total_kg": 9500}]})
        assert r.json() == {"inserted": 1, "skipped": 0}

    def test_within_request_dedupe(self, s, batch):
        row = {**R1, "shed": "2", "birds": 1111, "total_kg": 2222}
        r = s.post(f"{API}/batches/{batch['id']}/catches", json={"rows": [row, row]})
        assert r.json() == {"inserted": 1, "skipped": 1}
        assert len(catches(s, batch["id"])) == 5

    def test_delete_then_reinsert(self, s, batch):
        c = catches(s, batch["id"])
        target = next(x for x in c if x["birds"] == 1111)
        assert s.delete(f"{API}/batches/{batch['id']}/catches/{target['id']}").status_code == 200
        r = s.post(f"{API}/batches/{batch['id']}/catches", json={"rows": [{**R1, "shed": "2", "birds": 1111, "total_kg": 2222}]})
        assert r.json() == {"inserted": 1, "skipped": 0}

    def test_other_user_forbidden(self, batch):
        sess = requests.Session()
        r = sess.post(f"{API}/auth/register", json={"email": f"test_other_{uuid.uuid4().hex[:8]}@example.com", "password": "TestPass123!", "name": "TEST_Other"})
        sess.headers["Authorization"] = f"Bearer {r.json()['token']}"
        r = sess.post(f"{API}/batches/{batch['id']}/catches", json={"rows": [R1]})
        assert r.status_code in (403, 404)
