from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

import os
import re
import json
import uuid
import logging
from datetime import datetime, timezone, timedelta
from typing import List, Literal, Optional

import bcrypt
import jwt
import secrets
import hashlib
from html import escape
from email_service import send_email
from fastapi import FastAPI, APIRouter, HTTPException, Request, Response, Depends, UploadFile, File
from mtech import parse_mtech
from storage import put_object, get_object, init_storage, APP_NAME
from starlette.concurrency import run_in_threadpool
import io
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field, field_validator, model_validator


def iso_date(v):
    if v in (None, ""):
        return None
    try:
        return datetime.fromisoformat(str(v)[:10]).date().isoformat()
    except ValueError:
        raise ValueError("Date must be YYYY-MM-DD")

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

app = FastAPI()
api = APIRouter(prefix="/api")
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

JWT_ALGORITHM = "HS256"


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def new_id():
    return str(uuid.uuid4())


# ---------------- Auth ----------------
def hash_password(p: str) -> str:
    return bcrypt.hashpw(p.encode(), bcrypt.gensalt()).decode()


def verify_password(p: str, h: str) -> bool:
    return bcrypt.checkpw(p.encode(), h.encode())


def make_token(user_id: str, email: str, kind: str, delta: timedelta) -> str:
    payload = {"sub": user_id, "email": email, "type": kind, "exp": datetime.now(timezone.utc) + delta}
    return jwt.encode(payload, os.environ["JWT_SECRET"], algorithm=JWT_ALGORITHM)


def set_auth_cookies(response: Response, user):
    access = make_token(user["id"], user["email"], "access", timedelta(days=1))
    refresh = make_token(user["id"], user["email"], "refresh", timedelta(days=7))
    response.set_cookie("access_token", access, httponly=True, secure=True, samesite="none", max_age=86400, path="/")
    response.set_cookie("refresh_token", refresh, httponly=True, secure=True, samesite="none", max_age=604800, path="/")
    return access


def public_user(u):
    return {"id": u["id"], "email": u["email"], "name": u.get("name", ""), "role": u.get("role", "grower"),
            "business_name": u.get("business_name", ""), "integrator": u.get("integrator", "baiada"),
            "has_background": bool(u.get("background_path")),
            "theme": u.get("theme", "navy"), "mode": u.get("mode", "light")}


async def get_current_user(request: Request):
    token = request.cookies.get("access_token")
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        token = auth[7:]
    if not token:
        raise HTTPException(401, "Not authenticated")
    try:
        payload = jwt.decode(token, os.environ["JWT_SECRET"], algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid token")
    if payload.get("type") != "access":
        raise HTTPException(401, "Invalid token type")
    user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password_hash": 0})
    if not user:
        raise HTTPException(401, "User not found")
    return user


class RegisterIn(BaseModel):
    email: str
    password: str = Field(min_length=6)
    name: str = ""


class LoginIn(BaseModel):
    email: str
    password: str


@api.post("/auth/register")
async def register(body: RegisterIn, response: Response):
    email = body.email.strip().lower()
    if "@" not in email:
        raise HTTPException(400, "Invalid email")
    if await db.users.find_one({"email": email}):
        raise HTTPException(400, "Email already registered")
    user = {"id": new_id(), "email": email, "name": body.name.strip(), "role": "grower",
            "password_hash": hash_password(body.password), "created_at": now_iso()}
    await db.users.insert_one(user)
    token = set_auth_cookies(response, user)
    return {"user": public_user(user), "token": token}


@api.post("/auth/login")
async def login(body: LoginIn, request: Request, response: Response):
    email = body.email.strip().lower()
    ident = email
    att = await db.login_attempts.find_one({"identifier": ident})
    if att and att.get("count", 0) >= 5 and att.get("locked_until") and att["locked_until"] > now_iso():
        raise HTTPException(429, "Too many attempts. Try again in 15 minutes.")
    if att and att.get("locked_until") and att["locked_until"] <= now_iso():
        await db.login_attempts.delete_many({"identifier": ident})
        att = None
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(body.password, user["password_hash"]):
        count = (att.get("count", 0) if att else 0) + 1
        upd = {"count": count}
        if count >= 5:
            upd["locked_until"] = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()
        await db.login_attempts.update_one({"identifier": ident}, {"$set": upd}, upsert=True)
        raise HTTPException(401, "Invalid email or password")
    await db.login_attempts.delete_many({"identifier": ident})
    token = set_auth_cookies(response, user)
    return {"user": public_user(user), "token": token}


@api.post("/auth/logout")
async def logout(response: Response):
    response.delete_cookie("access_token", path="/")
    response.delete_cookie("refresh_token", path="/")
    return {"ok": True}


class ForgotIn(BaseModel):
    email: str


class ResetIn(BaseModel):
    token: str
    password: str = Field(min_length=6)


def reset_email_html(name: str, link: str) -> str:
    brand = escape(os.environ["EMAIL_FROM_NAME"])
    return (
        '<table role="presentation" width="100%" style="background:#f8fafc"><tr><td style="padding:32px;font-family:Arial,sans-serif;color:#0f172a">'
        f'<h2 style="color:#0F2942;margin:0 0 12px">Reset your {brand} password</h2>'
        f'<p>Hi {escape(name or "there")},</p>'
        '<p>Someone asked to reset the password for your account. Click the button below to choose a new one. The link works once and expires in 1 hour.</p>'
        f'<p style="margin:24px 0"><a href="{escape(link)}" style="background:#D4AF37;color:#0F2942;padding:12px 24px;border-radius:999px;text-decoration:none;font-weight:bold">Choose a new password</a></p>'
        '<p style="font-size:13px;color:#475569">If you did not ask for this, you can ignore this email. Your password will not change.</p>'
        f'<p style="font-size:12px;color:#888">Sent by {brand}. We never ask for your password by email.</p>'
        '</td></tr></table>'
    )


@api.post("/auth/forgot-password")
async def forgot_password(body: ForgotIn):
    email = body.email.strip().lower()
    user = await db.users.find_one({"email": email}, {"_id": 0})
    if user:
        recent = await db.password_reset_tokens.find_one(
            {"user_id": user["id"], "created_at": {"$gt": (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()}})
        if not recent:
            token = secrets.token_urlsafe(32)
            await db.password_reset_tokens.insert_one({
                "token_hash": hashlib.sha256(token.encode()).hexdigest(), "user_id": user["id"], "used": False,
                "created_at": now_iso(), "expires_at": datetime.now(timezone.utc) + timedelta(hours=1)})
            link = f"{os.environ['FRONTEND_URL'].rstrip('/')}/reset-password?token={token}"
            try:
                await send_email(to=email, subject=f"Reset your {os.environ['EMAIL_FROM_NAME']} password",
                                 html=reset_email_html(user.get("name"), link))
            except HTTPException:
                logger.exception("Reset email failed")
    return {"ok": True, "message": "If that email has an account, a reset link is on its way."}


@api.post("/auth/reset-password")
async def reset_password(body: ResetIn):
    h = hashlib.sha256(body.token.encode()).hexdigest()
    rec = await db.password_reset_tokens.find_one({"token_hash": h})
    if not rec or rec.get("used"):
        raise HTTPException(400, "This reset link is invalid or has already been used")
    exp = rec["expires_at"]
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise HTTPException(400, "This reset link has expired. Please request a new one.")
    user = await db.users.find_one({"id": rec["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(400, "Account not found")
    await db.users.update_one({"id": user["id"]}, {"$set": {"password_hash": hash_password(body.password), "password_changed": True}})
    await db.password_reset_tokens.update_many({"user_id": user["id"]}, {"$set": {"used": True}})
    await db.login_attempts.delete_many({"identifier": user["email"]})
    return {"ok": True}


@api.get("/auth/me")
async def me(user=Depends(get_current_user)):
    return public_user(user)


class ProfileIn(BaseModel):
    name: str = ""
    business_name: str = ""
    integrator: str = "baiada"
    apply_to_farms: bool = False

    @field_validator("integrator")
    @classmethod
    def _i(cls, v):
        v = (v or "").strip().lower()
        if v not in ("baiada", "inghams", "other"):
            raise ValueError("Integrator must be Baiada, Inghams or Other")
        return v


@api.put("/profile")
async def update_profile(body: ProfileIn, user=Depends(get_current_user)):
    await db.users.update_one({"id": user["id"]}, {"$set": {"name": body.name.strip()[:80],
                               "business_name": body.business_name.strip()[:120], "integrator": body.integrator}})
    if body.apply_to_farms:
        await db.farms.update_many({"user_id": user["id"]}, {"$set": {"integrator": body.integrator}})
    return public_user(await db.users.find_one({"id": user["id"]}, {"_id": 0, "password_hash": 0}))


class ThemeIn(BaseModel):
    theme: Literal["navy", "green", "red"] = "navy"
    mode: Literal["light", "dark"] = "light"


@api.put("/profile/theme")
async def update_theme(body: ThemeIn, user=Depends(get_current_user)):
    await db.users.update_one({"id": user["id"]}, {"$set": {"theme": body.theme, "mode": body.mode}})
    return public_user(await db.users.find_one({"id": user["id"]}, {"_id": 0, "password_hash": 0}))


@api.post("/profile/background")
async def upload_background(file: UploadFile = File(...), user=Depends(get_current_user)):
    from PIL import Image
    data = await file.read()
    if len(data) > 15 * 1024 * 1024:
        raise HTTPException(400, "Photo is too large (max 15 MB)")
    try:
        im = Image.open(io.BytesIO(data))
        im.thumbnail((2400, 2400))
        buf = io.BytesIO()
        im.convert("RGB").save(buf, "JPEG", quality=82, optimize=True)
    except Exception:
        raise HTTPException(400, "Please upload a JPG, PNG or WEBP photo")
    path = f"{APP_NAME}/uploads/{user['id']}/{new_id()}.jpg"
    try:
        res = await run_in_threadpool(put_object, path, buf.getvalue(), "image/jpeg")
    except Exception:
        logger.exception("Background upload failed")
        raise HTTPException(502, "Could not save the photo, please try again")
    await db.files.update_many({"user_id": user["id"], "kind": "background"}, {"$set": {"is_deleted": True}})
    await db.files.insert_one({"id": new_id(), "user_id": user["id"], "kind": "background", "storage_path": res["path"],
                               "original_filename": file.filename, "content_type": "image/jpeg",
                               "size": res.get("size"), "is_deleted": False, "created_at": now_iso()})
    await db.users.update_one({"id": user["id"]}, {"$set": {"background_path": res["path"]}})
    return {"ok": True}


@api.get("/profile/background")
async def get_background(user=Depends(get_current_user)):
    path = user.get("background_path")
    if not path:
        raise HTTPException(404, "No background photo")
    try:
        data, _ = await run_in_threadpool(get_object, path)
    except Exception:
        raise HTTPException(404, "Background photo not found")
    return Response(content=data, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=3600"})


@api.delete("/profile/background")
async def delete_background(user=Depends(get_current_user)):
    await db.files.update_many({"user_id": user["id"], "kind": "background"}, {"$set": {"is_deleted": True}})
    await db.users.update_one({"id": user["id"]}, {"$unset": {"background_path": ""}})
    return {"ok": True}


# ---------------- Models ----------------
class ShedIn(BaseModel):
    label: str
    area_m2: Optional[float] = None


class FarmIn(BaseModel):
    name: str
    integrator: str = "baiada"

    @field_validator("integrator")
    @classmethod
    def _integ(cls, v):
        return (v or "other").strip().lower()
    sheds: List[ShedIn] = []
    std_weight: float = 2.45
    cfcr_factor: float = 0.27
    cage_gain: float = 0.074
    target_fcr: Optional[float] = None


class BatchShedIn(BaseModel):
    label: str
    birds_placed: int = 0
    done: bool = False
    inventory: Optional[int] = None


class BatchIn(BaseModel):
    farm_id: str
    name: str
    placement_date: str
    sheds: List[BatchShedIn] = []
    closing_feed_kg: float = 0

    @field_validator("placement_date")
    @classmethod
    def _pd(cls, v):
        d = iso_date(v)
        if not d:
            raise ValueError("Placement date is required")
        return d
    status: str = "active"
    notes: str = ""


class DailyEntry(BaseModel):
    shed: str
    morts: int = 0
    culls: int = 0


class DailyIn(BaseModel):
    date: str
    entries: List[DailyEntry]


class FeedIn(BaseModel):
    date: str
    feed_type: str = "Starter"
    kg: float


class PickupRow(BaseModel):
    entity: Optional[str] = None
    date: str
    shed: str
    age: Optional[int] = None
    birds: int = Field(gt=0)
    total_kg: float = Field(gt=0)
    actual: Optional[float] = None

    _d = field_validator("date")(lambda cls, v: required_date(v))


class MtechApplyIn(BaseModel):
    type: str
    entity: Optional[str] = None
    sheds: Optional[list] = None
    deliveries: Optional[list] = None
    rows: Optional[List[PickupRow]] = None


def required_date(v):
    d = iso_date(v)
    if not d:
        raise ValueError("Date is required")
    return d


class CatchRow(BaseModel):
    date: str

    _d = field_validator("date")(lambda cls, v: required_date(v))
    shed: str
    age: Optional[float] = None
    birds: int
    estimate: Optional[float] = None
    actual: Optional[float] = None
    total_kg: float
    grower: str = ""


class CatchBulkIn(BaseModel):
    rows: List[CatchRow]


class ParseTextIn(BaseModel):
    text: str


class ParseAiIn(BaseModel):
    image_base64: Optional[str] = None
    text: Optional[str] = None


# ---------------- Helpers ----------------
async def own_farm(farm_id, user):
    farm = await db.farms.find_one({"id": farm_id, "user_id": user["id"]}, {"_id": 0})
    if not farm:
        raise HTTPException(404, "Farm not found")
    return farm


async def own_batch(batch_id, user):
    b = await db.batches.find_one({"id": batch_id, "user_id": user["id"]}, {"_id": 0})
    if not b:
        raise HTTPException(404, "Batch not found")
    return b


async def live_batch(batch_id, user):
    b = await own_batch(batch_id, user)
    if b.get("summary"):
        raise HTTPException(400, "This is an imported past result and can't take new records")
    return b


def norm_shed(s) -> str:
    s = str(s).strip().lower().replace("shed", "").replace("#", "").strip()
    try:
        f = float(s)
        return str(int(f)) if f.is_integer() else s
    except ValueError:
        return s


def safe_div(a, b):
    return a / b if b else None


def summary_totals(s, farm):
    std = farm.get("std_weight") or 2.45
    factor = farm.get("cfcr_factor") or 0.27
    gain_kg = farm.get("cage_gain") or 0.074
    placed, caught = s.get("placed") or 0, s.get("caught") or 0
    kg, feed = s.get("total_kg") or 0, s.get("feed_used") or 0
    avg_age, cards = s.get("avg_age"), s.get("card_morts")
    avg_wt = safe_div(kg, caught)
    fcr = safe_div(feed, kg) if feed else None
    cfcr = (fcr + (std - avg_wt) * factor) if (fcr and avg_wt) else None
    cage = (avg_age - (avg_wt - std) / gain_kg) if (avg_age and avg_wt) else None
    short = (placed - caught) if (placed and caught) else None
    liv = caught / placed * 100 if (placed and caught) else None

    def r(v, n=3):
        return round(v, n) if v is not None else None
    return {
        "placed": placed, "morts": short or 0, "caught": caught, "total_kg": kg, "remaining": 0,
        "feed_delivered": feed, "closing_feed_kg": 0, "feed_used": feed,
        "avg_weight": r(avg_wt), "avg_estimate": None, "est_diff": None,
        "fcr": r(fcr), "cfcr": r(cfcr), "cage": r(cage, 2), "avg_age": avg_age, "cage_gain": gain_kg,
        "first_catch": s.get("first_catch"), "last_catch": s.get("last_catch"),
        "settled_morts": short, "settled_morts_pct": r(short / placed * 100, 2) if short is not None else None,
        "card_morts": cards, "morts7_pct": s.get("morts7_pct"),
        "variance": (cards - short) if (cards is not None and short is not None) else None,
        "variance_pct": r((cards - short) / placed * 100, 3) if (cards is not None and short is not None and placed) else None,
        "mortality_pct": r(short / placed * 100, 2) if short is not None else None,
        "liveability_pct": r(liv, 2),
        "epef": r(liv * avg_wt / (avg_age * fcr) * 100, 0) if (liv and avg_wt and avg_age and fcr) else None,
        "daily_gain_g": r(avg_wt * 1000 / avg_age, 1) if (avg_wt and avg_age) else None,
        "kg_per_m2": None, "std_weight": std, "cfcr_factor": factor,
    }


async def compute_results(batch, farm):
    if batch.get("summary"):
        return {"batch": batch, "farm": farm, "sheds": [], "totals": summary_totals(batch["summary"], farm),
                "mortality_series": [], "feeds": [], "catches": [], "logs": []}
    logs = await db.daily_logs.find({"batch_id": batch["id"]}, {"_id": 0}).to_list(5000)
    feeds = await db.feed_deliveries.find({"batch_id": batch["id"]}, {"_id": 0}).to_list(2000)
    catches = await db.catches.find({"batch_id": batch["id"]}, {"_id": 0}).sort("date", 1).to_list(5000)
    areas = {norm_shed(s["label"]): s.get("area_m2") for s in farm.get("sheds", [])}
    have = {norm_shed(s["label"]) for s in batch.get("sheds", [])}
    batch["sheds"] = batch.get("sheds", []) + [
        {"label": s["label"], "birds_placed": 0} for s in farm.get("sheds", []) if norm_shed(s["label"]) not in have]
    have |= {norm_shed(s["label"]) for s in farm.get("sheds", [])}
    batch["sheds"] += [{"label": c["shed"], "birds_placed": 0}
                       for c in {norm_shed(c["shed"]): c for c in catches}.values() if norm_shed(c["shed"]) not in have]

    sheds = []
    for s in batch.get("sheds", []):
        key = norm_shed(s["label"])
        placed = s.get("birds_placed", 0) or 0
        shed_logs = [l for l in logs if norm_shed(l["shed"]) == key]
        dead = sum((l.get("morts", 0) + l.get("culls", 0)) for l in shed_logs)
        sc = [c for c in catches if norm_shed(c["shed"]) == key]
        birds = sum(c["birds"] for c in sc)
        done = bool(s.get("done")) or batch.get("status") == "closed"
        morts_auto = done and placed > 0 and birds > 0
        if morts_auto:
            dead = max(placed - birds, 0)
        kg = sum(c["total_kg"] for c in sc)
        age_w = sum((c.get("age") or 0) * c["birds"] for c in sc)
        est_w = [(c["estimate"], c["birds"]) for c in sc if c.get("estimate")]
        avg_est = safe_div(sum(e * b for e, b in est_w), sum(b for _, b in est_w))
        avg_wt = safe_div(kg, birds)
        area = areas.get(key)
        wl = sorted([l for l in shed_logs if l.get("weight")], key=lambda l: l["date"])
        sheds.append({
            "label": s["label"], "placed": placed, "morts": dead, "caught": birds, "total_kg": round(kg, 1),
            "remaining": max(placed - dead - birds, 0) if placed else None,
            "avg_weight": round(avg_wt, 3) if avg_wt else None,
            "avg_estimate": round(avg_est, 3) if avg_est else None,
            "est_diff": round(avg_wt - avg_est, 3) if (avg_wt and avg_est) else None,
            "mortality_pct": round(dead / placed * 100, 2) if placed else None,
            "liveability_pct": round((placed - dead) / placed * 100, 2) if placed else None,
            "avg_age": round(age_w / birds, 2) if birds else None,
            "kg_per_m2": round(kg / area, 2) if area else None,
            "catches": len(sc), "done": done, "inventory": s.get("inventory"),
            "last_weight": wl[-1]["weight"] if wl else None, "last_weight_age": wl[-1].get("age") if wl else None,
            "weights": [{"date": l["date"], "age": l.get("age"), "weight": l["weight"]} for l in wl], "morts_auto": morts_auto, "morts_logged": sum((l.get("morts", 0) + l.get("culls", 0)) for l in shed_logs),
        })

    placed = sum(s["placed"] for s in sheds)
    dead = sum(s["morts"] for s in sheds)
    caught = sum(s["caught"] for s in sheds)
    kg = sum(s["total_kg"] for s in sheds)
    feed_in = sum(f["kg"] for f in feeds)
    feed_used = max(feed_in - (batch.get("closing_feed_kg") or 0), 0)
    avg_wt = safe_div(kg, caught)
    fcr = safe_div(feed_used, kg) if feed_used else None
    std = farm.get("std_weight") or 2.45
    factor = farm.get("cfcr_factor") or 0.27
    gain_kg = farm.get("cage_gain") or 0.074
    cfcr = (fcr + (std - avg_wt) * factor) if (fcr and avg_wt) else None
    age_w = sum((s["avg_age"] or 0) * s["caught"] for s in sheds)
    avg_age = safe_div(age_w, caught)
    cage = (avg_age - (avg_wt - std) / gain_kg) if (avg_age and avg_wt) else None
    card_morts = sum(s["morts_logged"] for s in sheds)
    shortfall = (placed - caught) if (placed and caught) else None
    try:
        start = datetime.fromisoformat(batch["placement_date"]).date()
    except (ValueError, KeyError):
        start = None

    def log_age(l):
        if l.get("age") is not None:
            return l["age"]
        try:
            return (datetime.fromisoformat(l["date"]).date() - start).days if start else None
        except ValueError:
            return None
    morts7 = sum(l.get("morts", 0) + l.get("culls", 0) for l in logs if (log_age(l) is not None and log_age(l) <= 7))
    est_rows = [s for s in sheds if s["avg_estimate"] and s["caught"]]
    avg_est = safe_div(sum(s["avg_estimate"] * s["caught"] for s in est_rows), sum(s["caught"] for s in est_rows))
    total_area = sum(a for a in areas.values() if a)
    liv = (placed - dead) / placed * 100 if placed else None
    epef = (liv * avg_wt / (avg_age * fcr) * 100) if (liv and avg_wt and avg_age and fcr) else None
    gain = (avg_wt * 1000 / avg_age) if (avg_wt and avg_age) else None
    cdates = [c["date"] for c in catches if c.get("date")]

    # daily cumulative mortality series
    by_date = {}
    for l in logs:
        by_date[l["date"]] = by_date.get(l["date"], 0) + l.get("morts", 0) + l.get("culls", 0)
    cum, series = 0, []
    for d in sorted(by_date):
        cum += by_date[d]
        series.append({"date": d, "morts": by_date[d], "cum_morts": cum,
                       "cum_pct": round(cum / placed * 100, 2) if placed else 0})

    def r(v, n=3):
        return round(v, n) if v is not None else None

    return {
        "batch": batch, "farm": farm, "sheds": sheds,
        "totals": {
            "placed": placed, "morts": dead, "caught": caught, "total_kg": round(kg, 1),
            "remaining": max(placed - dead - caught, 0) if placed else None, "feed_delivered": round(feed_in, 1),
            "closing_feed_kg": batch.get("closing_feed_kg") or 0, "feed_used": round(feed_used, 1),
            "avg_weight": r(avg_wt), "avg_estimate": r(avg_est),
            "est_diff": r(avg_wt - avg_est) if (avg_wt and avg_est) else None,
            "fcr": r(fcr), "cfcr": r(cfcr), "cage": r(cage, 2), "avg_age": r(avg_age, 2), "cage_gain": gain_kg,
            "first_catch": min(cdates) if cdates else None, "last_catch": max(cdates) if cdates else None,
            "settled_morts": shortfall, "settled_morts_pct": r(shortfall / placed * 100, 2) if shortfall is not None else None,
            "card_morts": card_morts, "morts7_pct": r(morts7 / placed * 100, 3) if placed else None,
            "variance": (card_morts - shortfall) if shortfall is not None else None,
            "variance_pct": r((card_morts - shortfall) / placed * 100, 3) if (shortfall is not None and placed) else None,
            "mortality_pct": r(dead / placed * 100, 2) if placed else None,
            "liveability_pct": r(liv, 2), "epef": r(epef, 0), "daily_gain_g": r(gain, 1),
            "kg_per_m2": r(kg / total_area, 2) if total_area else None,
            "std_weight": std, "cfcr_factor": factor,
        },
        "mortality_series": series,
        "feeds": sorted(feeds, key=lambda f: f["date"]),
        "catches": catches,
        "logs": logs,
    }


# ---------------- Farms ----------------
@api.get("/farms")
async def list_farms(user=Depends(get_current_user)):
    return await db.farms.find({"user_id": user["id"]}, {"_id": 0}).sort("created_at", 1).to_list(500)


@api.post("/farms")
async def create_farm(body: FarmIn, user=Depends(get_current_user)):
    doc = {"id": new_id(), "user_id": user["id"], **body.model_dump(), "created_at": now_iso()}
    await db.farms.insert_one(doc)
    doc.pop("_id", None)
    return doc


@api.put("/farms/{farm_id}")
async def update_farm(farm_id: str, body: FarmIn, user=Depends(get_current_user)):
    await own_farm(farm_id, user)
    await db.farms.update_one({"id": farm_id}, {"$set": body.model_dump()})
    return await own_farm(farm_id, user)


@api.delete("/farms/{farm_id}")
async def delete_farm(farm_id: str, user=Depends(get_current_user)):
    await own_farm(farm_id, user)
    batch_ids = [b["id"] for b in await db.batches.find({"farm_id": farm_id}, {"id": 1}).to_list(1000)]
    for coll in (db.daily_logs, db.feed_deliveries, db.catches):
        await coll.delete_many({"batch_id": {"$in": batch_ids}})
    await db.batches.delete_many({"farm_id": farm_id})
    await db.farms.delete_one({"id": farm_id})
    return {"ok": True}


# ---------------- Batches ----------------
@api.get("/batches")
async def list_batches(farm_id: Optional[str] = None, user=Depends(get_current_user)):
    q = {"user_id": user["id"]}
    if farm_id:
        q["farm_id"] = farm_id
    batches = await db.batches.find(q, {"_id": 0}).sort("placement_date", -1).to_list(1000)
    farms = {f["id"]: f for f in await db.farms.find({"user_id": user["id"]}, {"_id": 0}).to_list(500)}
    out = []
    for b in batches:
        farm = farms.get(b["farm_id"])
        if not farm:
            continue
        res = await compute_results(b, farm)
        out.append({**b, "farm_name": farm["name"], "integrator": farm.get("integrator"), "totals": res["totals"]})
    return out


@api.post("/batches")
async def create_batch(body: BatchIn, user=Depends(get_current_user)):
    await own_farm(body.farm_id, user)
    doc = {"id": new_id(), "user_id": user["id"], **body.model_dump(), "created_at": now_iso()}
    await db.batches.insert_one(doc)
    doc.pop("_id", None)
    return doc


@api.put("/batches/{batch_id}")
async def update_batch(batch_id: str, body: BatchIn, user=Depends(get_current_user)):
    await own_batch(batch_id, user)
    await own_farm(body.farm_id, user)
    await db.batches.update_one({"id": batch_id, "user_id": user["id"]}, {"$set": body.model_dump()})
    return await own_batch(batch_id, user)


@api.delete("/batches/{batch_id}")
async def delete_batch(batch_id: str, user=Depends(get_current_user)):
    await own_batch(batch_id, user)
    for coll in (db.daily_logs, db.feed_deliveries, db.catches):
        await coll.delete_many({"batch_id": batch_id})
    await db.batches.delete_one({"id": batch_id, "user_id": user["id"]})
    return {"ok": True}


@api.get("/batches/{batch_id}/results")
async def batch_results(batch_id: str, user=Depends(get_current_user)):
    b = await own_batch(batch_id, user)
    farm = await own_farm(b["farm_id"], user)
    return await compute_results(b, farm)


# ---------------- Daily logs ----------------
@api.post("/batches/{batch_id}/daily")
async def save_daily(batch_id: str, body: DailyIn, user=Depends(get_current_user)):
    await live_batch(batch_id, user)
    for e in body.entries:
        await db.daily_logs.update_one(
            {"batch_id": batch_id, "date": body.date, "shed": e.shed},
            {"$set": {"batch_id": batch_id, "user_id": user["id"], "date": body.date, "shed": e.shed,
                      "morts": e.morts, "culls": e.culls}},
            upsert=True)
    return {"ok": True}


@api.delete("/batches/{batch_id}/daily/{date}")
async def delete_daily(batch_id: str, date: str, user=Depends(get_current_user)):
    await own_batch(batch_id, user)
    await db.daily_logs.delete_many({"batch_id": batch_id, "date": date})
    return {"ok": True}


# ---------------- Feed ----------------
@api.post("/batches/{batch_id}/feed")
async def add_feed(batch_id: str, body: FeedIn, user=Depends(get_current_user)):
    await live_batch(batch_id, user)
    doc = {"id": new_id(), "batch_id": batch_id, "user_id": user["id"], **body.model_dump()}
    await db.feed_deliveries.insert_one(doc)
    doc.pop("_id", None)
    return doc


@api.delete("/batches/{batch_id}/feed/{feed_id}")
async def delete_feed(batch_id: str, feed_id: str, user=Depends(get_current_user)):
    await own_batch(batch_id, user)
    await db.feed_deliveries.delete_one({"id": feed_id, "batch_id": batch_id})
    return {"ok": True}


# ---------------- Catches ----------------
NUM_RE = re.compile(r"^-?\d[\d,]*(\.\d+)?$")
DATE_RE = re.compile(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})\b")
HEADER_WORDS = {"grower", "shed", "#", "shed#", "age", "bird", "bird#", "birds", "estimate", "actual",
                "total", "kg", "total kg", "weight", "weights", "no", "no."}


def parse_catch_text(text: str):
    date = None
    m = DATE_RE.search(text)
    if m:
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if y < 100:
            y += 2000
        try:
            date = datetime(y, mo, d).date().isoformat()
        except ValueError:
            date = None
    rows = []
    tokens = [t for t in re.split(r"[\s|]+", DATE_RE.sub(" ", text)) if t]
    words, nums = [], []

    def grower_name():
        idx = max([i for i, w in enumerate(words) if w.lower() in HEADER_WORDS] or [-1])
        return " ".join(words[idx + 1:]).strip()

    def flush_row():
        if len(nums) >= 6:
            shed, age, birds, est, act, tot = nums[-6:]
            grower = grower_name()
            rows.append({"grower": grower, "shed": norm_shed(shed), "age": float(age), "birds": int(float(birds)),
                         "estimate": float(est), "actual": float(act), "total_kg": float(tot)})
            return True
        if len(nums) == 5:
            shed, age, birds, act, tot = nums
            grower = grower_name()
            rows.append({"grower": grower, "shed": norm_shed(shed), "age": float(age), "birds": int(float(birds)),
                         "estimate": None, "actual": float(act), "total_kg": float(tot)})
            return True
        return False

    for t in tokens:
        clean = t.replace(",", "")
        if NUM_RE.match(t):
            nums.append(clean)
            if len(nums) == 6:
                flush_row()
                words, nums = [], []
        else:
            if nums:
                flush_row()
                words, nums = [], []
            words.append(t)
    if nums:
        flush_row()
    return {"date": date, "rows": rows}


@api.post("/catches/parse-text")
async def parse_text(body: ParseTextIn, user=Depends(get_current_user)):
    return parse_catch_text(body.text)


HISTORY_PROMPT = """You read poultry grower batch settlement/result sheets (e.g. Baiada pool batch results).
Return ONLY JSON, no markdown:
{"farm": str|null, "batch": str|null, "placement_date": "YYYY-MM-DD"|null, "placed": int|null, "first_catch": "YYYY-MM-DD"|null,
"last_catch": "YYYY-MM-DD"|null, "caught": int|null, "total_kg": number|null, "avg_age": number|null,
"card_morts": int|null, "morts7_pct": number|null, "feed_used": number|null,
"sheet_avg_weight": number|null, "sheet_fcr": number|null, "sheet_cfcr": number|null, "sheet_cage": number|null}
Rules: dates are Australian day/month/year. placed = birds placed. caught = settled birds. total_kg = settled kg.
avg_age = AVE AGE (days). card_morts = Total Cards Morts. morts7_pct = 7 Day Mort % as a number (0.924 for 0.924%).
feed_used = Kilos used. sheet_cage = Correct Age value. Use null when missing."""


class HistoryIn(BaseModel):
    farm_id: str
    name: str
    placement_date: str
    placed: int = Field(gt=0)
    caught: int = Field(gt=0)
    total_kg: float = Field(gt=0)
    feed_used: float = Field(gt=0)
    avg_age: Optional[float] = Field(default=None, gt=0)
    first_catch: Optional[str] = None
    last_catch: Optional[str] = None
    card_morts: Optional[int] = Field(default=None, ge=0)
    morts7_pct: Optional[float] = Field(default=None, ge=0)

    _dates = field_validator("placement_date", "first_catch", "last_catch")(lambda cls, v: iso_date(v))

    @model_validator(mode="after")
    def check_caught(self):
        if not self.placement_date:
            raise ValueError("Placed date is required")
        if self.caught > self.placed:
            raise ValueError("Birds settled can't be more than birds placed")
        return self


@api.post("/history/parse")
async def history_parse(file: UploadFile = File(...), user=Depends(get_current_user)):
    import base64
    from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent
    data = await file.read()
    if len(data) > 15 * 1024 * 1024:
        raise HTTPException(400, "File too large")
    chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=f"hist-{new_id()}",
                   system_message=HISTORY_PROMPT).with_model("gemini", "gemini-3.1-pro-preview")
    if data[:4] == b"%PDF":
        from mtech import pdf_text
        text = "\n".join(pdf_text(data))[:20000]
        msg = UserMessage(text=f"Read this result sheet:\n\n{text}")
    else:
        msg = UserMessage(text="Read this result sheet.", file_contents=[ImageContent(image_base64=base64.b64encode(data).decode())])
    try:
        raw = await chat.send_message(msg)
        out = json.loads(re.search(r"\{.*\}", raw, re.S).group(0))
    except Exception:
        logger.exception("History parse failed")
        raise HTTPException(422, "Could not read this result sheet. Try a clearer photo or type the numbers in.")
    return out


@api.post("/history")
async def create_history(body: HistoryIn, user=Depends(get_current_user)):
    farm = await own_farm(body.farm_id, user)
    s = body.model_dump()
    doc = {"id": new_id(), "user_id": user["id"], "farm_id": farm["id"], "name": body.name, "entity": body.name,
           "placement_date": body.placement_date, "sheds": [], "closing_feed_kg": 0, "status": "closed",
           "notes": "Imported result sheet", "summary": {k: v for k, v in s.items() if k not in ("farm_id", "name")},
           "created_at": now_iso()}
    await db.batches.insert_one(doc)
    doc.pop("_id", None)
    return doc


AI_PROMPT = """You read poultry weighbridge catch tables (Baiada, Inghams etc).
Extract every data row. Return ONLY JSON, no markdown, in this exact shape:
{"date": "YYYY-MM-DD or null", "rows": [{"grower": str, "shed": str, "age": number|null, "birds": int, "estimate": number|null, "actual": number|null, "total_kg": number}]}
Rules: shed is the shed number only (e.g. "2"). birds = bird count. estimate/actual are average bird weights in kg.
total_kg is the total live weight. Dates like 21/10/26 are day/month/year (Australian). If actual weight is missing compute total_kg/birds."""


@api.post("/catches/parse-ai")
async def parse_ai(body: ParseAiIn, user=Depends(get_current_user)):
    from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent
    if not body.image_base64 and not body.text:
        raise HTTPException(400, "Provide an image or text")
    chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=f"parse-{new_id()}",
                   system_message=AI_PROMPT).with_model("gemini", "gemini-3.1-pro-preview")
    if body.image_base64:
        b64 = body.image_base64.split(",", 1)[1] if body.image_base64.startswith("data:") else body.image_base64
        msg = UserMessage(text="Extract the catch table from this image.", file_contents=[ImageContent(image_base64=b64)])
    else:
        msg = UserMessage(text=f"Extract the catch table from this text:\n\n{body.text}")
    try:
        raw = await chat.send_message(msg)
    except Exception as e:
        logger.exception("AI parse failed")
        raise HTTPException(502, f"AI could not read the catch: {e}")
    m = re.search(r"\{.*\}", raw, re.S)
    if not m:
        raise HTTPException(422, "AI could not find a catch table")
    try:
        data = json.loads(m.group(0))
    except json.JSONDecodeError:
        raise HTTPException(422, "AI could not read the catch table")
    rows = []
    for r in data.get("rows", []):
        try:
            birds = int(float(r.get("birds") or 0))
            total = float(r.get("total_kg") or 0)
            if not birds or not total:
                continue
            rows.append({"grower": r.get("grower") or "", "shed": norm_shed(r.get("shed", "")),
                         "age": float(r["age"]) if r.get("age") not in (None, "") else None, "birds": birds,
                         "estimate": float(r["estimate"]) if r.get("estimate") not in (None, "") else None,
                         "actual": float(r["actual"]) if r.get("actual") not in (None, "") else round(total / birds, 3),
                         "total_kg": total})
        except (TypeError, ValueError):
            continue
    return {"date": data.get("date") if data.get("date") not in ("null", "") else None, "rows": rows}


@api.post("/batches/{batch_id}/catches")
async def add_catches(batch_id: str, body: CatchBulkIn, user=Depends(get_current_user)):
    await live_batch(batch_id, user)
    existing = await db.catches.find({"batch_id": batch_id}, {"_id": 0, "shed": 1, "birds": 1, "total_kg": 1}).to_list(5000)
    seen = {(norm_shed(c["shed"]), int(c["birds"]), round(float(c["total_kg"]), 1)) for c in existing}
    docs, skipped = [], 0
    for r in body.rows:
        k = (norm_shed(r.shed), int(r.birds), round(float(r.total_kg), 1))
        if k in seen:
            skipped += 1
            continue
        seen.add(k)
        docs.append({"id": new_id(), "batch_id": batch_id, "user_id": user["id"], **r.model_dump(),
                     "shed": norm_shed(r.shed), "created_at": now_iso()})
    if docs:
        await db.catches.insert_many(docs)
    return {"inserted": len(docs), "skipped": skipped}


@api.delete("/batches/{batch_id}/catches/{catch_id}")
async def delete_catch(batch_id: str, catch_id: str, user=Depends(get_current_user)):
    await own_batch(batch_id, user)
    await db.catches.delete_one({"id": catch_id, "batch_id": batch_id})
    return {"ok": True}


# ---------------- Analytics ----------------
@api.get("/analytics/history")
async def history(farm_id: Optional[str] = None, user=Depends(get_current_user)):
    items = await list_batches(farm_id, user)
    items.sort(key=lambda b: b["placement_date"])
    return [{"id": b["id"], "name": b["name"], "farm_name": b["farm_name"], "integrator": b.get("integrator"),
             "placement_date": b["placement_date"], "status": b.get("status"), **b["totals"]} for b in items]


@api.post("/mtech/parse")
async def mtech_parse(file: UploadFile = File(...), user=Depends(get_current_user)):
    data = await file.read()
    if len(data) > 15 * 1024 * 1024:
        raise HTTPException(400, "File too large")
    try:
        res = parse_mtech(data)
    except Exception:
        logger.exception("MTech parse failed")
        raise HTTPException(422, "Could not read this PDF. Upload an MTech Flock Record Card or Farm Feed Transactions PDF.")
    if res["type"] == "unknown":
        raise HTTPException(422, "This doesn't look like an MTech Flock Record Card, Farm Feed Transactions or Grower Pickup Report.")
    return {**res, "filename": file.filename}


@api.post("/batches/{batch_id}/mtech")
async def mtech_apply(batch_id: str, body: MtechApplyIn, user=Depends(get_current_user)):
    b = await live_batch(batch_id, user)
    upd = {}
    if body.entity:
        upd["entity"] = body.entity
    if body.type == "flock":
        sheds = {norm_shed(s["label"]): s for s in b.get("sheds", [])}
        dates = []
        for s in body.sheds or []:
            k = norm_shed(s["label"])
            cur = sheds.get(k, {"label": str(s["label"]), "birds_placed": 0, "done": False})
            cur["birds_placed"] = int(s.get("placed") or 0)
            cur["inventory"] = s.get("inventory")
            sheds[k] = cur
            if s.get("placement_date"):
                dates.append(s["placement_date"])
            await db.daily_logs.delete_many({"batch_id": batch_id, "shed": cur["label"]})
            docs = [{"batch_id": batch_id, "user_id": user["id"], "date": d["date"], "shed": cur["label"],
                     "age": d.get("age"), "morts": int(d.get("morts") or 0), "culls": int(d.get("culls") or 0),
                     "weight": d.get("weight"), "source": "mtech"} for d in s.get("days", [])]
            if docs:
                await db.daily_logs.insert_many(docs)
        upd["sheds"] = sorted(sheds.values(), key=lambda x: int(norm_shed(x["label"])) if norm_shed(x["label"]).isdigit() else 999)
        if dates:
            upd["placement_date"] = min(dates)
    elif body.type == "feed":
        await db.feed_deliveries.delete_many({"batch_id": batch_id, "source": "mtech"})
        docs = [{"id": new_id(), "batch_id": batch_id, "user_id": user["id"], "date": d["date"],
                 "feed_type": d.get("feed_type") or "Other", "kg": float(d["kg"]), "ref": d.get("ref"),
                 "trans_type": d.get("trans_type"), "source": "mtech"} for d in body.deliveries or []]
        if docs:
            await db.feed_deliveries.insert_many(docs)
    elif body.type == "pickup":
        existing = await db.catches.find({"batch_id": batch_id}, {"_id": 0}).to_list(5000)
        index = {}
        for c in existing:
            index.setdefault((norm_shed(c["shed"]), int(c["birds"]), round(float(c["total_kg"]), 1)), c)
        docs, seen = [], set()
        for r in [x.model_dump() for x in body.rows or []]:
            if body.entity and r.get("entity") and r["entity"] != body.entity:
                continue
            k = (norm_shed(r["shed"]), int(r["birds"]), round(float(r["total_kg"]), 1))
            if k in seen:
                continue
            seen.add(k)
            old = index.get(k) or {}
            docs.append({"id": new_id(), "batch_id": batch_id, "user_id": user["id"], "date": r["date"],
                         "grower": old.get("grower", ""), "shed": norm_shed(r["shed"]), "age": r.get("age"),
                         "birds": int(r["birds"]), "estimate": old.get("estimate"),
                         "actual": r.get("actual") or old.get("actual"), "total_kg": float(r["total_kg"]),
                         "source": "mtech", "created_at": now_iso()})
        if not docs:
            raise HTTPException(400, "No pickups found for this batch in the report")
        await db.catches.delete_many({"batch_id": batch_id})
        await db.catches.insert_many(docs)
        if upd:
            await db.batches.update_one({"id": batch_id, "user_id": user["id"]}, {"$set": upd})
        return {"ok": True, "inserted": len(docs), "replaced": len(existing),
                "kept_estimates": sum(1 for d in docs if d["estimate"] is not None)}
    else:
        raise HTTPException(400, "Unknown import type")
    if upd:
        await db.batches.update_one({"id": batch_id, "user_id": user["id"]}, {"$set": upd})
    return {"ok": True}


@api.get("/analytics/overlay")
async def overlay(batch_id: Optional[str] = None, user=Depends(get_current_user)):
    cutoff = (datetime.now(timezone.utc) - timedelta(days=365)).date().isoformat()
    q = {"user_id": user["id"], "placement_date": {"$gte": cutoff}}
    current = await own_batch(batch_id, user) if batch_id else None
    if current:
        q["farm_id"] = current["farm_id"]
    batches = await db.batches.find(q, {"_id": 0}).sort("placement_date", 1).to_list(200)
    if current and not any(b["id"] == current["id"] for b in batches):
        batches.append(current)
    farms = {f["id"]: f for f in await db.farms.find({"user_id": user["id"]}, {"_id": 0}).to_list(500)}
    out = []
    for b in batches:
        farm = farms.get(b["farm_id"])
        if not farm:
            continue
        res = await compute_results(b, farm)
        try:
            start = datetime.fromisoformat(b["placement_date"]).date()
        except (ValueError, TypeError):
            continue
        placed = res["totals"]["placed"] or 0
        by_age, w_age = {}, {}
        for l in res["logs"]:
            try:
                age = l.get("age") if l.get("age") is not None else (datetime.fromisoformat(l["date"]).date() - start).days
            except ValueError:
                continue
            by_age[age] = by_age.get(age, 0) + l.get("morts", 0) + l.get("culls", 0)
            if l.get("weight"):
                w_age.setdefault(age, []).append(l["weight"])
        cum, mort = 0, []
        for a in sorted(by_age):
            cum += by_age[a]
            mort.append({"age": a, "pct": round(cum / placed * 100, 2) if placed else None})
        weight = [{"age": a, "w": round(sum(v) / len(v), 3)} for a, v in sorted(w_age.items())]
        out.append({"id": b["id"], "name": b["name"], "farm_name": farm["name"], "placement_date": b["placement_date"],
                    "status": b.get("status"), "is_current": bool(current and b["id"] == current["id"]),
                    "mort": mort, "weight": weight, "totals": res["totals"]})
    return out


@api.get("/")
async def root():
    return {"message": "FlockPro Results API"}


app.include_router(api)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup():
    try:
        await run_in_threadpool(init_storage)
    except Exception:
        logger.exception("Storage init failed")
    await db.users.create_index("email", unique=True)
    await db.login_attempts.create_index("identifier")
    await db.password_reset_tokens.create_index("expires_at", expireAfterSeconds=0)
    await db.password_reset_tokens.create_index("token_hash")
    await db.farms.create_index("user_id")
    await db.batches.create_index("user_id")
    await db.catches.create_index("batch_id")
    await db.daily_logs.create_index([("batch_id", 1), ("date", 1), ("shed", 1)])
    email = os.environ["ADMIN_EMAIL"].lower()
    pw = os.environ["ADMIN_PASSWORD"]
    existing = await db.users.find_one({"email": email})
    if not existing:
        await db.users.insert_one({"id": new_id(), "email": email, "name": "Owner", "role": "admin",
                                   "password_hash": hash_password(pw), "created_at": now_iso()})
    elif not existing.get("password_changed") and not verify_password(pw, existing["password_hash"]):
        await db.users.update_one({"email": email}, {"$set": {"password_hash": hash_password(pw)}})


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
