# Settlement sheet reproduction (Baiada DOUBLE B POOL batch 2601) - corrected age / CFCR / variance
import os, uuid, pytest, requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
EMAIL = f"TEST_settle_{uuid.uuid4().hex[:6]}@example.com"
PW = "TestPass123!"
STATE = {}


@pytest.fixture(scope="module")
def s():
    ses = requests.Session()
    r = ses.post(f"{BASE_URL}/api/auth/register", json={"email": EMAIL, "password": PW, "name": "TEST_Settle"})
    assert r.status_code == 200, r.text
    ses.headers["Authorization"] = f"Bearer {r.json()['token']}"
    yield ses
    for fid in STATE.get("farms", []):
        ses.delete(f"{BASE_URL}/api/farms/{fid}")


def test_farm_defaults(s):
    r = s.post(f"{BASE_URL}/api/farms", json={"name": "TEST_DOUBLE B POOL", "integrator": "baiada", "sheds": [{"label": "1"}]})
    assert r.status_code == 200
    f = r.json()
    assert f["std_weight"] == 2.45 and f["cfcr_factor"] == 0.27 and f["cage_gain"] == 0.074
    STATE["farm"] = f
    STATE["farms"] = [f["id"]]


def test_build_batch(s):
    r = s.post(f"{BASE_URL}/api/batches", json={"farm_id": STATE["farm"]["id"], "name": "2601",
               "placement_date": "2026-03-20", "sheds": [{"label": "1", "birds_placed": 526815}]})
    assert r.status_code == 200, r.text
    bid = r.json()["id"]
    STATE["bid"] = bid
    r = s.post(f"{BASE_URL}/api/batches/{bid}/catches", json={"rows": [
        {"date": "2026-04-22", "shed": "1", "age": 33, "birds": 284561, "total_kg": 800000},
        {"date": "2026-05-11", "shed": "1", "age": 52, "birds": 225983, "total_kg": 767081}]})
    assert r.json()["inserted"] == 2
    assert s.post(f"{BASE_URL}/api/batches/{bid}/feed", json={"date": "2026-03-20", "kg": 2385180}).status_code == 200
    assert s.post(f"{BASE_URL}/api/batches/{bid}/daily", json={"date": "2026-03-25", "entries": [{"shed": "1", "morts": 4868}]}).status_code == 200
    assert s.post(f"{BASE_URL}/api/batches/{bid}/daily", json={"date": "2026-04-10", "entries": [{"shed": "1", "morts": 22023}]}).status_code == 200


def test_results_match_sheet(s):
    t = s.get(f"{BASE_URL}/api/batches/{STATE['bid']}/results").json()["totals"]
    print(t)
    assert t["placed"] == 526815
    assert t["first_catch"] == "2026-04-22" and t["last_catch"] == "2026-05-11"
    assert t["caught"] == 510544 and round(t["total_kg"]) == 1567081
    assert t["avg_weight"] == 3.069
    assert t["avg_age"] == 41.41
    assert t["cage"] == 33.04
    assert t["settled_morts"] == 16271 and t["settled_morts_pct"] == 3.09
    assert abs(t["morts7_pct"] - 0.924) < 0.001
    assert t["card_morts"] == 26891 and t["variance"] == 10620
    assert abs(t["variance_pct"] - 2.016) < 0.001
    assert round(t["feed_used"]) == 2385180
    assert t["fcr"] == 1.522 and t["cfcr"] == 1.355


def test_edit_farm_params_changes_results(s):
    f = dict(STATE["farm"]); f.update({"std_weight": 3.0, "cfcr_factor": 0.3, "cage_gain": 0.08})
    f = {k: f[k] for k in ("name", "integrator", "sheds", "std_weight", "cfcr_factor", "cage_gain")}
    r = s.put(f"{BASE_URL}/api/farms/{STATE['farm']['id']}", json=f)
    assert r.status_code == 200 and r.json()["cage_gain"] == 0.08
    t = s.get(f"{BASE_URL}/api/batches/{STATE['bid']}/results").json()["totals"]
    wt = 1567081 / 510544
    fcr = 2385180 / 1567081
    assert abs(t["cfcr"] - (fcr + (3.0 - wt) * 0.3)) < 0.0015
    assert abs(t["cage"] - (41.41 - (wt - 3.0) / 0.08)) < 0.011
    assert t["std_weight"] == 3.0 and t["cage_gain"] == 0.08
    # restore defaults for UI test
    f.update({"std_weight": 2.45, "cfcr_factor": 0.27, "cage_gain": 0.074})
    s.put(f"{BASE_URL}/api/farms/{STATE['farm']['id']}", json=f)
    t = s.get(f"{BASE_URL}/api/batches/{STATE['bid']}/results").json()["totals"]
    assert t["cage"] == 33.04 and t["cfcr"] == 1.355


def test_list_and_history(s):
    b = s.get(f"{BASE_URL}/api/batches").json()
    assert b[0]["totals"]["cage"] == 33.04
    h = s.get(f"{BASE_URL}/api/analytics/history").json()
    assert h[0]["cage"] == 33.04 and h[0]["cfcr"] == 1.355
