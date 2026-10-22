# Setup TEST_ user + farm + ACTIVE 6-shed batch; shed 1 has 10 catches (scroll test), 2 feed rows. For wide-layout overview UI testing
import os, uuid, json, requests
API = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/") + "/api"
s = requests.Session()
email = f"test_ui_wide_{uuid.uuid4().hex[:6]}@example.com"
r = s.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST_UIWide"})
token = r.json()["token"]
s.headers["Authorization"] = f"Bearer {token}"
labels = [str(i) for i in range(1, 7)]
f = s.post(f"{API}/farms", json={"name": "TEST_WideFarm", "sheds": [{"label": l} for l in labels]}).json()
sheds = [{"label": l, "birds_placed": 10000} for l in labels]
b = s.post(f"{API}/batches", json={"farm_id": f["id"], "name": "TEST_WideBatch", "placement_date": "2026-01-01", "sheds": sheds}).json()
rows = [{"date": f"2026-02-{d:02d}", "shed": "1", "age": 30 + d, "birds": 200 + d, "total_kg": 400 + d * 10} for d in range(1, 11)]
rows += [{"date": "2026-02-05", "shed": l, "age": 35, "birds": 500, "total_kg": 1100} for l in labels[1:]]
print(s.post(f"{API}/batches/{b['id']}/catches", json={"rows": rows}).json().get("inserted"))
for kg in (5000, 7000):
    s.post(f"{API}/batches/{b['id']}/feed", json={"date": "2026-01-02", "feed_type": "Starter", "kg": kg})
print(json.dumps({"email": email, "token": token, "batch": b["id"]}))
