# Setup TEST_ user + farm(5 sheds) + batch A (placements/catches/morts) + empty batch B for Shed Ranking UI testing
import os, uuid, json, requests
API = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/") + "/api"
s = requests.Session()
email = f"test_ui_rank_{uuid.uuid4().hex[:6]}@example.com"
r = s.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST_UIRank"})
tok = r.json()["token"]
s.headers["Authorization"] = f"Bearer {tok}"
f = s.post(f"{API}/farms", json={"name": "TEST_RankFarm", "sheds": [{"label": str(i)} for i in range(1, 6)]}).json()
b = s.post(f"{API}/batches", json={"farm_id": f["id"], "name": "TEST_RankBatch", "placement_date": "2026-01-01",
                                   "sheds": [{"label": "1", "birds_placed": 1000}, {"label": "2", "birds_placed": 1000},
                                             {"label": "3", "birds_placed": 1000}, {"label": "4", "birds_placed": 1000}]}).json()
s.post(f"{API}/batches/{b['id']}/daily", json={"date": "2026-01-05", "entries": [
    {"shed": "1", "morts": 10}, {"shed": "2", "morts": 50}, {"shed": "3", "morts": 30}, {"shed": "4", "morts": 5}]})
rows = [
    {"date": "2026-01-30", "shed": "1", "age": 29, "birds": 500, "total_kg": 1100},   # 2.200
    {"date": "2026-01-30", "shed": "2", "age": 29, "birds": 500, "total_kg": 1250},   # 2.500
    {"date": "2026-01-30", "shed": "3", "age": 29, "birds": 500, "total_kg": 950},    # 1.900
]
print(s.post(f"{API}/batches/{b['id']}/catches", json={"rows": rows}).status_code, file=__import__("sys").stderr)
b2 = s.post(f"{API}/batches", json={"farm_id": f["id"], "name": "TEST_RankEmpty", "placement_date": "2026-01-10", "sheds": []}).json()
res = s.get(f"{API}/batches/{b['id']}/results").json()
print(json.dumps({"email": email, "token": tok, "batch": b["id"], "batch2": b2.get("id"), "farm": f["id"],
                  "sheds": [(x["label"], x["placed"], x["caught"], x["avg_weight"], x["liveability_pct"]) for x in res["sheds"]],
                  "tot": (res["totals"]["avg_weight"], res["totals"]["liveability_pct"])}))
