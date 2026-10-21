# UI setup for settlement sheet test (batch 2601 reproduction): prints email token farm_id batch_id
import os
import uuid

import requests

API = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/") + "/api"
email = f"test_ui_settle_{uuid.uuid4().hex[:6]}@example.com"
r = requests.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST_ UI Settle"})
tok = r.json()["token"]
s = requests.Session()
s.headers["Authorization"] = f"Bearer {tok}"
farm = s.post(f"{API}/farms", json={"name": "TEST_DOUBLE B POOL", "integrator": "baiada", "sheds": [{"label": "1"}]}).json()
b = s.post(f"{API}/batches", json={"farm_id": farm["id"], "name": "2601", "placement_date": "2026-03-20",
                                    "sheds": [{"label": "1", "birds_placed": 526815}]}).json()
s.post(f"{API}/batches/{b['id']}/catches", json={"rows": [
    {"date": "2026-04-22", "shed": "1", "age": 33, "birds": 284561, "total_kg": 800000},
    {"date": "2026-05-11", "shed": "1", "age": 52, "birds": 225983, "total_kg": 767081}]})
s.post(f"{API}/batches/{b['id']}/feed", json={"date": "2026-03-20", "kg": 2385180})
s.post(f"{API}/batches/{b['id']}/daily", json={"date": "2026-03-25", "entries": [{"shed": "1", "morts": 4868}]})
s.post(f"{API}/batches/{b['id']}/daily", json={"date": "2026-04-10", "entries": [{"shed": "1", "morts": 22023}]})
print(email, tok, farm["id"], b["id"])
