# Setup TEST_ user + farm(4 sheds) + batch + catches on 2 dates for Sheds-tab UI testing
import os, uuid, json, requests
API = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/") + "/api"
s = requests.Session()
email = f"test_ui_sheds_{uuid.uuid4().hex[:6]}@example.com"
r = s.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST_UISheds"})
s.headers["Authorization"] = f"Bearer {r.json()['token']}"
f = s.post(f"{API}/farms", json={"name": "TEST_UIShedFarm", "sheds": [{"label": str(i)} for i in range(1, 5)]}).json()
b = s.post(f"{API}/batches", json={"farm_id": f["id"], "name": "TEST_UIBatch", "placement_date": "2026-01-01",
                                   "sheds": [{"label": "1", "birds_placed": 1000}, {"label": "2", "birds_placed": 1000}]}).json()
s.post(f"{API}/batches/{b['id']}/daily", json={"date": "2026-01-05", "entries": [{"shed": "1", "morts": 10, "culls": 2}]})
rows = [
    {"date": "2026-01-30", "shed": "1", "age": 29, "birds": 500, "total_kg": 1000},
    {"date": "2026-01-25", "shed": "1", "age": 24, "birds": 300, "total_kg": 450},
    {"date": "2026-01-30", "shed": "2", "age": 29, "birds": 900, "total_kg": 1800},
]
s.post(f"{API}/batches/{b['id']}/catches", json={"rows": rows})
print(json.dumps({"email": email, "batch": b["id"], "farm": f["id"]}))
