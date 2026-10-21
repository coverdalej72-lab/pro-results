# UI setup for catch dedupe test: TEST_ user with 1 farm + exactly 1 active batch. Prints JSON {email, batch}
import json
import os
import uuid

import requests

API = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/") + "/api"
email = f"test_ui_dedupe_{uuid.uuid4().hex[:6]}@example.com"
r = requests.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST_ Dedupe"})
s = requests.Session()
s.headers["Authorization"] = f"Bearer {r.json()['token']}"
farm = s.post(f"{API}/farms", json={"name": "TEST_DedupeFarm", "integrator": "baiada", "sheds": [{"label": "1"}, {"label": "2"}]}).json()
sheds = [{"label": "1", "birds_placed": 20000}, {"label": "2", "birds_placed": 20000}]
b = s.post(f"{API}/batches", json={"farm_id": farm["id"], "name": "TEST_DD", "placement_date": "2026-01-05", "sheds": sheds}).json()
print(json.dumps({"email": email, "batch": b["id"], "farm": farm["id"]}))
