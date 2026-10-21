# Forgot / Reset password feature tests (iteration 3)
import os
import time
import uuid
import hashlib
from datetime import datetime, timezone, timedelta

import pytest
import requests
from pymongo import MongoClient

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
mongo = MongoClient(os.environ.get("MONGO_URL", "mongodb://localhost:27017"))
db = mongo[os.environ.get("DB_NAME", "test_database")]

OWNER_EMAIL = "coverdalej72@gmail.com"
OWNER_PW = "ProResults2026!"


def sha(t):
    return hashlib.sha256(t.encode()).hexdigest()


@pytest.fixture(scope="module")
def test_user():
    email = f"test_reset_{uuid.uuid4().hex[:8]}@resend.dev"
    r = requests.post(f"{BASE_URL}/api/auth/register", json={"email": email, "password": "OldPass123", "name": "TEST_Reset"})
    assert r.status_code == 200, r.text
    u = r.json()["user"]
    yield {"email": email, "id": u["id"]}
    db.password_reset_tokens.delete_many({"user_id": u["id"]})
    db.login_attempts.delete_many({"identifier": email})
    db.users.delete_many({"id": u["id"]})


def insert_token(uid, raw, expires_delta=timedelta(hours=1), used=False):
    db.password_reset_tokens.insert_one({"token_hash": sha(raw), "user_id": uid, "used": used,
                                         "created_at": datetime.now(timezone.utc).isoformat(),
                                         "expires_at": datetime.now(timezone.utc) + expires_delta})


# Forgot-password: no enumeration
def test_forgot_unknown_email_ok():
    r = requests.post(f"{BASE_URL}/api/auth/forgot-password", json={"email": f"nobody_{uuid.uuid4().hex[:6]}@resend.dev"})
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_forgot_known_creates_token_and_throttles(test_user):
    r = requests.post(f"{BASE_URL}/api/auth/forgot-password", json={"email": test_user["email"].upper()})
    assert r.status_code == 200 and r.json()["ok"] is True
    toks = list(db.password_reset_tokens.find({"user_id": test_user["id"]}))
    assert len(toks) == 1
    t = toks[0]
    assert len(t["token_hash"]) == 64 and t["used"] is False
    exp = t["expires_at"].replace(tzinfo=timezone.utc)
    delta = exp - datetime.now(timezone.utc)
    assert timedelta(minutes=55) < delta <= timedelta(hours=1)
    # repeat within 1 min -> no new token
    r2 = requests.post(f"{BASE_URL}/api/auth/forgot-password", json={"email": test_user["email"]})
    assert r2.status_code == 200
    assert db.password_reset_tokens.count_documents({"user_id": test_user["id"]}) == 1


def test_forgot_same_message_for_known_unknown(test_user):
    a = requests.post(f"{BASE_URL}/api/auth/forgot-password", json={"email": test_user["email"]}).json()
    b = requests.post(f"{BASE_URL}/api/auth/forgot-password", json={"email": "zz_none@resend.dev"}).json()
    assert a == b


# Reset-password
def test_reset_invalid_token():
    r = requests.post(f"{BASE_URL}/api/auth/reset-password", json={"token": "nope_" + uuid.uuid4().hex, "password": "Whatever1"})
    assert r.status_code == 400
    assert "invalid" in r.json()["detail"].lower()


def test_reset_expired_token(test_user):
    raw = "TESTEXPIRED_" + uuid.uuid4().hex
    insert_token(test_user["id"], raw, expires_delta=timedelta(minutes=-5))
    r = requests.post(f"{BASE_URL}/api/auth/reset-password", json={"token": raw, "password": "NewPass456"})
    assert r.status_code == 400
    assert "expired" in r.json()["detail"].lower()


def test_reset_short_password(test_user):
    raw = "TESTSHORT_" + uuid.uuid4().hex
    insert_token(test_user["id"], raw)
    r = requests.post(f"{BASE_URL}/api/auth/reset-password", json={"token": raw, "password": "123"})
    assert r.status_code == 422


def test_reset_success_and_reuse(test_user):
    raw = "TESTOK_" + uuid.uuid4().hex
    insert_token(test_user["id"], raw)
    r = requests.post(f"{BASE_URL}/api/auth/reset-password", json={"token": raw, "password": "NewPass456"})
    assert r.status_code == 200 and r.json()["ok"] is True
    # new pw works
    l1 = requests.post(f"{BASE_URL}/api/auth/login", json={"email": test_user["email"], "password": "NewPass456"})
    assert l1.status_code == 200 and l1.json()["user"]["email"] == test_user["email"]
    # old pw fails
    l2 = requests.post(f"{BASE_URL}/api/auth/login", json={"email": test_user["email"], "password": "OldPass123"})
    assert l2.status_code == 401
    # reuse fails
    r2 = requests.post(f"{BASE_URL}/api/auth/reset-password", json={"token": raw, "password": "Another789"})
    assert r2.status_code == 400
    assert "already been used" in r2.json()["detail"]
    # all other tokens for user invalidated
    assert db.password_reset_tokens.count_documents({"user_id": test_user["id"], "used": False}) == 0


def test_reset_clears_lockout(test_user):
    db.login_attempts.update_one({"identifier": test_user["email"]},
                                 {"$set": {"count": 5, "locked_until": (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()}}, upsert=True)
    raw = "TESTLOCK_" + uuid.uuid4().hex
    insert_token(test_user["id"], raw)
    r = requests.post(f"{BASE_URL}/api/auth/reset-password", json={"token": raw, "password": "Unlocked999"})
    assert r.status_code == 200
    l = requests.post(f"{BASE_URL}/api/auth/login", json={"email": test_user["email"], "password": "Unlocked999"})
    assert l.status_code == 200


def test_owner_login_still_works():
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": OWNER_EMAIL, "password": OWNER_PW})
    assert r.status_code == 200
    assert r.json()["user"]["role"] == "admin"
