# Helper: create TEST_ user + known reset token (TESTTOKEN123) for UI test; `cleanup` arg removes them
import os, sys, hashlib, requests
from datetime import datetime, timezone, timedelta
from pymongo import MongoClient

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
db = MongoClient(os.environ.get("MONGO_URL", "mongodb://localhost:27017"))[os.environ.get("DB_NAME", "test_database")]
EMAIL = "test_reset_ui@resend.dev"

if len(sys.argv) > 1 and sys.argv[1] == "cleanup":
    u = db.users.find_one({"email": EMAIL})
    if u:
        db.password_reset_tokens.delete_many({"user_id": u["id"]})
    db.login_attempts.delete_many({"identifier": EMAIL})
    db.users.delete_many({"email": EMAIL})
    db.password_reset_tokens.delete_many({"token_hash": hashlib.sha256(b"TESTTOKEN123").hexdigest()})
    print("cleaned")
    sys.exit()

db.users.delete_many({"email": EMAIL})
r = requests.post(f"{BASE}/api/auth/register", json={"email": EMAIL, "password": "OldPass123", "name": "TEST_UI"})
uid = r.json()["user"]["id"]
db.password_reset_tokens.delete_many({"token_hash": hashlib.sha256(b"TESTTOKEN123").hexdigest()})
db.password_reset_tokens.insert_one({"token_hash": hashlib.sha256(b"TESTTOKEN123").hexdigest(), "user_id": uid, "used": False,
                                     "created_at": datetime.now(timezone.utc).isoformat(),
                                     "expires_at": datetime.now(timezone.utc) + timedelta(hours=1)})
print("setup", uid)
