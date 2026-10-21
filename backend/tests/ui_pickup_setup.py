# UI setup for MTech pickup import: prints email, token, batch id, farm id (one pasted catch with wrong date/age)
import os
import uuid

import requests

API = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/") + "/api"
email = f"test_ui_pickup_{uuid.uuid4().hex[:6]}@example.com"
r = requests.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST_ UI Pickup"})
tok = r.json()["token"]
s = requests.Session()
s.headers["Authorization"] = f"Bearer {tok}"
farm = s.post(f"{API}/farms", json={"name": "TEST_ UI Pickup Farm", "integrator": "Baiada",
                                     "sheds": [{"label": str(i), "area_m2": 2000} for i in range(1, 13)]}).json()
b = s.post(f"{API}/batches", json={"farm_id": farm["id"], "name": "TEST_2604", "placement_date": "2026-09-07",
                                    "entity": "2604",
                                    "sheds": [{"label": str(i), "birds_placed": 20000} for i in range(1, 13)]}).json()
s.post(f"{API}/batches/{b['id']}/catches", json={"rows": [
    {"date": "2026-10-22", "shed": "2", "age": 44, "birds": 4224, "total_kg": 11711, "actual": 2.77}]})
print(email, tok, b["id"], farm["id"])
