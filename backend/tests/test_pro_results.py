# Pro Results backend regression tests: auth, farms, batches, daily, feed, catches parse/save, results, isolation, analytics
import os
import io
import base64
import uuid
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
OWNER = {"email": "coverdalej72@gmail.com", "password": "ProResults2026!"}

EMAIL_TAB = "GROWER\tSHED #\tAGE\tBIRD #\tESTIMATE\tACTUAL\tTOTAL KG\n21/10/26\nDouble B\t2\t43\t4224\t3.10\t2.77\t11711\nDouble B\t3\t43\t4100\t3.05\t2.80\t11480\n"
EMAIL_CELL = "GROWER\nSHED #\nAGE\nBIRD #\nESTIMATE\nACTUAL\nTOTAL KG\nDouble B\n5\n44\n4,000\n3.10\n2.90\n11,600\nDouble B\n6\n44\n3000\n3.10\n3.00\n9000\n"


def _reg(name):
    s = requests.Session()
    email = f"test_{name}_{uuid.uuid4().hex[:6]}@example.com"
    r = s.post(f"{BASE_URL}/api/auth/register", json={"email": email, "password": "Passw0rd!", "name": f"TEST_{name}"})
    assert r.status_code == 200, r.text
    tok = r.json()["token"]
    s.headers.update({"Authorization": f"Bearer {tok}"})
    return s, r


@pytest.fixture(scope="module")
def ua():
    s, _ = _reg("a")
    return s


@pytest.fixture(scope="module")
def ub():
    s, _ = _reg("b")
    return s


@pytest.fixture(scope="module")
def farm(ua):
    r = ua.post(f"{BASE_URL}/api/farms", json={"name": "TEST_Farm Baiada", "integrator": "baiada",
                                              "sheds": [{"label": l} for l in ["2", "3", "5", "6", "8"]],
                                              "std_weight": 2.5, "cfcr_factor": 0.3125})
    assert r.status_code == 200, r.text
    f = r.json()
    yield f
    ua.delete(f"{BASE_URL}/api/farms/{f['id']}")


@pytest.fixture(scope="module")
def batch(ua, farm):
    r = ua.post(f"{BASE_URL}/api/batches", json={"farm_id": farm["id"], "name": "TEST_B1", "placement_date": "2026-09-08",
                                                "sheds": [{"label": l, "birds_placed": 5000} for l in ["2", "3", "5", "6", "8"]]})
    assert r.status_code == 200, r.text
    return r.json()


# Auth
class TestAuth:
    def test_owner_login(self):
        r = requests.post(f"{BASE_URL}/api/auth/login", json=OWNER)
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["user"]["role"] == "admin" and d["token"]
        assert "access_token" in r.cookies or "access_token" in r.headers.get("set-cookie", "")
        assert "httponly" in r.headers.get("set-cookie", "").lower()

    def test_me_and_bad_login(self, ua):
        assert ua.get(f"{BASE_URL}/api/auth/me").status_code == 200
        r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": "nobody_x@example.com", "password": "bad"})
        assert r.status_code == 401
        assert requests.get(f"{BASE_URL}/api/farms").status_code == 401

    def test_duplicate_register(self):
        s, r = _reg("dup")
        email = r.json()["user"]["email"]
        r2 = requests.post(f"{BASE_URL}/api/auth/register", json={"email": email, "password": "Passw0rd!"})
        assert r2.status_code == 400

    def test_bruteforce_lockout(self):
        s, r = _reg("lock")
        email = r.json()["user"]["email"]
        codes = [requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": "wrong"}).status_code for _ in range(6)]
        assert codes[-1] == 429, codes


# Farms & batches
class TestFarmBatch:
    def test_farm_sheds(self, ua, farm):
        fs = ua.get(f"{BASE_URL}/api/farms").json()
        f = next(x for x in fs if x["id"] == farm["id"])
        assert [s["label"] for s in f["sheds"]] == ["2", "3", "5", "6", "8"]
        assert f["integrator"] == "baiada"

    def test_batch_listed(self, ua, batch):
        bs = ua.get(f"{BASE_URL}/api/batches").json()
        assert any(b["id"] == batch["id"] for b in bs)

    def test_isolation(self, ub, farm, batch):
        assert ub.get(f"{BASE_URL}/api/batches/{batch['id']}/results").status_code == 404
        assert ub.delete(f"{BASE_URL}/api/farms/{farm['id']}").status_code == 404
        assert ub.post(f"{BASE_URL}/api/batches/{batch['id']}/feed", json={"date": "2026-09-09", "kg": 1}).status_code == 404
        assert ub.post(f"{BASE_URL}/api/batches", json={"farm_id": farm["id"], "name": "x", "placement_date": "2026-01-01"}).status_code == 404
        assert all(f["id"] != farm["id"] for f in ub.get(f"{BASE_URL}/api/farms").json())
        assert ub.get(f"{BASE_URL}/api/analytics/history").json() == []


# Catch parsing
class TestParse:
    def test_parse_tab(self, ua):
        d = ua.post(f"{BASE_URL}/api/catches/parse-text", json={"text": EMAIL_TAB}).json()
        assert d["date"] == "2026-10-21"
        assert len(d["rows"]) == 2
        r0 = d["rows"][0]
        assert r0["grower"] == "Double B" and r0["shed"] == "2" and r0["birds"] == 4224 and r0["total_kg"] == 11711
        assert r0["estimate"] == 3.10 and r0["actual"] == 2.77 and r0["age"] == 43

    def test_parse_cell_per_line(self, ua):
        d = ua.post(f"{BASE_URL}/api/catches/parse-text", json={"text": EMAIL_CELL}).json()
        assert len(d["rows"]) == 2, d
        assert d["rows"][0]["birds"] == 4000 and d["rows"][0]["total_kg"] == 11600 and d["rows"][0]["shed"] == "5"

    def test_parse_ai_image(self, ua):
        from PIL import Image, ImageDraw, ImageFont
        img = Image.new("RGB", (900, 220), "white")
        dr = ImageDraw.Draw(img)
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
        except Exception:
            font = ImageFont.load_default()
        lines = ["Catch date 21/10/26", "GROWER   SHED #   AGE   BIRD #   ESTIMATE   ACTUAL   TOTAL KG",
                 "Double B     2        43     4224       3.10        2.77      11711",
                 "Double B     3        43     4100       3.05        2.80      11480"]
        for i, l in enumerate(lines):
            dr.text((20, 20 + i * 45), l, fill="black", font=font)
        buf = io.BytesIO()
        img.save(buf, "PNG")
        b64 = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
        r = ua.post(f"{BASE_URL}/api/catches/parse-ai", json={"image_base64": b64}, timeout=90)
        assert r.status_code == 200, r.text
        d = r.json()
        assert len(d["rows"]) == 2, d
        assert {x["birds"] for x in d["rows"]} == {4224, 4100}


# Daily, feed, catches -> results
class TestResults:
    def test_full_flow(self, ua, batch, farm):
        bid = batch["id"]
        r = ua.post(f"{BASE_URL}/api/batches/{bid}/daily", json={"date": "2026-09-10", "entries": [
            {"shed": "2", "morts": 10, "culls": 2}, {"shed": "3", "morts": 5, "culls": 0}]})
        assert r.status_code == 200
        # upsert same date overrides
        ua.post(f"{BASE_URL}/api/batches/{bid}/daily", json={"date": "2026-09-10", "entries": [{"shed": "2", "morts": 20, "culls": 0}]})
        f = ua.post(f"{BASE_URL}/api/batches/{bid}/feed", json={"date": "2026-09-08", "feed_type": "Starter", "kg": 30000}).json()
        ua.post(f"{BASE_URL}/api/batches/{bid}/feed", json={"date": "2026-09-20", "feed_type": "Grower", "kg": 15000})
        ua.post(f"{BASE_URL}/api/batches/{bid}/catches", json={"rows": [
            {"date": "2026-10-21", "shed": "2", "age": 43, "birds": 4224, "estimate": 3.10, "actual": 2.77, "total_kg": 11711},
            {"date": "2026-10-21", "shed": "3", "age": 41, "birds": 4100, "estimate": 3.05, "actual": 2.80, "total_kg": 11480}]})
        body = {**{k: batch[k] for k in ["farm_id", "name", "placement_date", "sheds", "status", "notes"]}, "closing_feed_kg": 5000}
        assert ua.put(f"{BASE_URL}/api/batches/{bid}", json=body).status_code == 200
        res = ua.get(f"{BASE_URL}/api/batches/{bid}/results").json()
        t = res["totals"]
        kg = 11711 + 11480
        birds = 8324
        assert t["feed_used"] == 40000
        assert t["caught"] == birds and t["total_kg"] == kg
        assert abs(t["avg_weight"] - kg / birds) < 0.001
        fcr = 40000 / kg
        assert abs(t["fcr"] - fcr) < 0.001
        assert abs(t["cfcr"] - (fcr + (2.5 - kg / birds) * 0.3125)) < 0.001
        # Baiada correct age: avg_age - (avg_wt - std) / cage_gain (default 0.074)
        assert abs(t["cage"] - ((43 * 4224 + 41 * 4100) / birds - (kg / birds - 2.5) / 0.074)) < 0.01
        assert t["morts"] == 25  # 20 (shed 2 overridden) + 5
        s2 = next(s for s in res["sheds"] if s["label"] == "2")
        assert s2["morts"] == 20 and abs(s2["avg_weight"] - 11711 / 4224) < 0.001
        assert s2["liveability_pct"] == round((5000 - 20) / 5000 * 100, 2)
        assert s2["est_diff"] == round(11711 / 4224 - 3.10, 3)
        # delete feed & catch
        assert ua.delete(f"{BASE_URL}/api/batches/{bid}/feed/{f['id']}").status_code == 200
        res2 = ua.get(f"{BASE_URL}/api/batches/{bid}/results").json()
        assert res2["totals"]["feed_used"] == 10000
        cid = res2["catches"][0]["id"]
        assert ua.delete(f"{BASE_URL}/api/batches/{bid}/catches/{cid}").status_code == 200
        assert len(ua.get(f"{BASE_URL}/api/batches/{bid}/results").json()["catches"]) == 1

    def test_history(self, ua, batch):
        h = ua.get(f"{BASE_URL}/api/analytics/history").json()
        assert any(x["id"] == batch["id"] and "cfcr" in x for x in h)
