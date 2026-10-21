# UI setup for past-result import test: prints email token farm_id
import os
import uuid

import requests

API = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/") + "/api"
email = f"test_ui_hist_{uuid.uuid4().hex[:6]}@example.com"
r = requests.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST_ UI Hist"})
tok = r.json()["token"]
s = requests.Session()
s.headers["Authorization"] = f"Bearer {tok}"
farm = s.post(f"{API}/farms", json={"name": "TEST_DOUBLE B POOL", "integrator": "baiada", "sheds": [{"label": "1"}]}).json()
print(email, tok, farm["id"])
