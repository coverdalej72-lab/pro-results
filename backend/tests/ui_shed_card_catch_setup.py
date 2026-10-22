# Setup TEST_ user + farm + ACTIVE batch (sheds 1,2; shed 1 has 1 catch) + CLOSED batch, for shed-card Add catch UI testing
import os, uuid, json, requests
API = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/") + "/api"
s = requests.Session()
email = f"test_ui_shedcatch_{uuid.uuid4().hex[:6]}@example.com"
r = s.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST_UIShedCatch"})
token = r.json()["token"]
s.headers["Authorization"] = f"Bearer {token}"
f = s.post(f"{API}/farms", json={"name": "TEST_ShedCatchFarm", "sheds": [{"label": "1"}, {"label": "2"}]}).json()
sheds = [{"label": "1", "birds_placed": 1000}, {"label": "2", "birds_placed": 1000}]
b = s.post(f"{API}/batches", json={"farm_id": f["id"], "name": "TEST_ActiveBatch", "placement_date": "2026-01-01", "sheds": sheds}).json()
s.post(f"{API}/batches/{b['id']}/catches", json={"rows": [{"date": "2026-01-25", "shed": "1", "age": 24, "birds": 300, "total_kg": 450}]})
c = s.post(f"{API}/batches", json={"farm_id": f["id"], "name": "TEST_ClosedBatch", "placement_date": "2025-11-01", "sheds": sheds}).json()
cb = s.get(f"{API}/batches/{c['id']}/results").json()["batch"]
cb["status"] = "closed"
s.put(f"{API}/batches/{c['id']}", json=cb)
print(json.dumps({"email": email, "token": token, "batch": b["id"], "closed": c["id"]}))
