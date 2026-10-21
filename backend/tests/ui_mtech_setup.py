# UI setup for MTech import / overlay tests: prints email, cur batch id, old batch id, farm id
import os
import uuid

import requests

API = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/") + "/api"
email = f"test_ui_mtech_{uuid.uuid4().hex[:6]}@example.com"
r = requests.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST_ UI MTech"})
s = requests.Session()
s.headers["Authorization"] = f"Bearer {r.json()['token']}"
farm = s.post(f"{API}/farms", json={"name": "TEST_ UI Farm", "integrator": "Baiada",
                                     "sheds": [{"label": str(i), "area_m2": 2000} for i in range(1, 13)]}).json()
old = s.post(f"{API}/batches", json={"farm_id": farm["id"], "name": "TEST_June", "placement_date": "2026-06-01",
                                      "status": "closed", "sheds": [{"label": "1", "birds_placed": 40000}]}).json()
for d, m in (("2026-06-02", 50), ("2026-06-05", 120), ("2026-06-10", 60), ("2026-06-20", 80)):
    s.post(f"{API}/batches/{old['id']}/daily", json={"date": d, "entries": [{"shed": "1", "morts": m, "culls": 5}]})
cur = s.post(f"{API}/batches", json={"farm_id": farm["id"], "name": "TEST_Sept", "placement_date": "2026-09-10"}).json()
print(email, cur["id"], old["id"], farm["id"])
