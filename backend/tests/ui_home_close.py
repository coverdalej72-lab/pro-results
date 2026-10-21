# Helper: close a batch via API. usage: python ui_home_close.py TOKEN BATCH_ID
import os
import sys

import requests

API = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/") + "/api"
s = requests.Session()
s.headers["Authorization"] = f"Bearer {sys.argv[1]}"
b = s.get(f"{API}/batches/{sys.argv[2]}/results").json()["batch"]
b["status"] = "closed"
r = s.put(f"{API}/batches/{sys.argv[2]}", json=b)
print(r.status_code, r.json().get("status"))
