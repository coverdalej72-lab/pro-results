# UI setup for Home current-batch test: prints JSON {email, token, farm, a, b, closed, hist}
import json
import os
import uuid

import requests

API = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/") + "/api"
email = f"test_ui_home_{uuid.uuid4().hex[:6]}@example.com"
r = requests.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST_ Home"})
tok = r.json()["token"]
s = requests.Session()
s.headers["Authorization"] = f"Bearer {tok}"
farm = s.post(f"{API}/farms", json={"name": "TEST_HomeFarm", "integrator": "baiada", "sheds": [{"label": "1"}, {"label": "2"}]}).json()
sheds = [{"label": "1", "birds_placed": 20000}, {"label": "2", "birds_placed": 20000}]
a = s.post(f"{API}/batches", json={"farm_id": farm["id"], "name": "TEST_A", "placement_date": "2026-01-05", "sheds": sheds}).json()
b = s.post(f"{API}/batches", json={"farm_id": farm["id"], "name": "TEST_B", "placement_date": "2025-12-20", "sheds": sheds}).json()
c = s.post(f"{API}/batches", json={"farm_id": farm["id"], "name": "TEST_OLD", "placement_date": "2025-10-01", "sheds": sheds, "status": "closed"}).json()
h = s.post(f"{API}/history", json={"farm_id": farm["id"], "name": "TEST_HIST", "placement_date": "2025-08-01", "placed": 40000,
                                    "caught": 38000, "total_kg": 95000, "feed_used": 150000}).json()
print(json.dumps({"email": email, "token": tok, "farm": farm["id"], "a": a["id"], "b": b["id"], "closed": c["id"], "hist": h.get("id"), "hist_raw": h if "id" not in h else None}))
