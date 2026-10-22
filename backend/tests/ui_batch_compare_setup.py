# Setup TEST_ users for Batch vs Batch UI testing: user A has 2601 + 2602 history, user B has only 1 batch
import os, uuid, json, requests
API = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/") + "/api"


def mk_user(tag):
    s = requests.Session()
    email = f"test_ui_compare_{tag}_{uuid.uuid4().hex[:6]}@example.com"
    r = s.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST_Compare"})
    token = r.json()["token"]
    s.headers["Authorization"] = f"Bearer {token}"
    f = s.post(f"{API}/farms", json={"name": "TEST_BaiadaFarm", "integrator": "baiada", "std_weight": 2.45, "cfcr_factor": 0.27, "cage_gain": 0.074}).json()
    return s, email, token, f


s, email, token, f = mk_user("a")
h1 = s.post(f"{API}/history", json={"farm_id": f["id"], "name": "2601", "placement_date": "2026-03-20", "placed": 526815, "caught": 510544,
            "total_kg": 1567081, "feed_used": 2385180, "avg_age": 41.41, "first_catch": "2026-04-22", "last_catch": "2026-05-11",
            "card_morts": 26891, "morts7_pct": 0.924})
h2 = s.post(f"{API}/history", json={"farm_id": f["id"], "name": "2602", "placement_date": "2026-05-15", "placed": 532589, "caught": 516048,
            "total_kg": 1456895, "feed_used": 2296220, "avg_age": 41.44, "first_catch": "2026-06-16", "last_catch": "2026-07-09",
            "card_morts": 24746, "morts7_pct": 1.272})
t1 = s.get(f"{API}/batches/{h1.json()['id']}/results").json()["totals"]
t2 = s.get(f"{API}/batches/{h2.json()['id']}/results").json()["totals"]

s2, email2, token2, f2 = mk_user("b")
s2.post(f"{API}/history", json={"farm_id": f2["id"], "name": "TEST_Only", "placement_date": "2026-03-20", "placed": 1000, "caught": 950,
        "total_kg": 2800, "feed_used": 4500, "avg_age": 40})
print(json.dumps({"email": email, "token": token, "id2601": h1.json()["id"], "id2602": h2.json()["id"], "t2601": t1, "t2602": t2,
                  "email2": email2, "token2": token2}, indent=1))
