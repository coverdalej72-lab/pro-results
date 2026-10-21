# MTech PDF import (parse/apply) + 12-month overlay analytics regression tests
import os
import uuid
from pathlib import Path

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
FLOCK = Path("/app/tests/flock.pdf")
FEED = Path("/app/tests/feed.pdf")


def register():
    email = f"test_mtech_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST_ mtech"})
    assert r.status_code == 200, r.text
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def ctx():
    s = register()
    farm = s.post(f"{API}/farms", json={"name": "TEST_ MTech farm", "integrator": "Baiada",
                                         "sheds": [{"label": str(i), "area_m2": 2000} for i in range(1, 13)]}).json()
    cur = s.post(f"{API}/batches", json={"farm_id": farm["id"], "name": "TEST_cur", "placement_date": "2026-09-10"}).json()
    old = s.post(f"{API}/batches", json={"farm_id": farm["id"], "name": "TEST_old", "placement_date": "2026-06-01",
                                          "sheds": [{"label": "1", "birds_placed": 40000}]}).json()
    for d, m in (("2026-06-02", 50), ("2026-06-05", 120), ("2026-06-10", 60)):
        s.post(f"{API}/batches/{old['id']}/daily", json={"date": d, "entries": [{"shed": "1", "morts": m, "culls": 5}]})
    ancient = s.post(f"{API}/batches", json={"farm_id": farm["id"], "name": "TEST_ancient", "placement_date": "2025-05-01"}).json()
    farm2 = s.post(f"{API}/farms", json={"name": "TEST_ other farm", "sheds": [{"label": "1"}]}).json()
    other = s.post(f"{API}/batches", json={"farm_id": farm2["id"], "name": "TEST_otherfarm", "placement_date": "2026-08-01"}).json()
    c = {"s": s, "farm": farm, "farm2": farm2, "cur": cur, "old": old, "ancient": ancient, "other": other}
    yield c
    s.delete(f"{API}/farms/{farm['id']}")
    s.delete(f"{API}/farms/{farm2['id']}")


def minimal_pdf(text):
    stream = f"BT /F1 24 Tf 100 700 Td ({text}) Tj ET".encode()
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offs = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    x = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offs)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF" % (len(objs) + 1, x)
    return out


def parse(s, path, mime="application/pdf"):
    with open(path, "rb") as f:
        return s.post(f"{API}/mtech/parse", files={"file": (Path(path).name, f, mime)})


# ---- parse ----
def test_parse_flock(ctx):
    r = parse(ctx["s"], FLOCK)
    assert r.status_code == 200, r.text
    d = r.json()
    ctx["flock"] = d
    assert d["type"] == "flock" and d["entity"] == "2604"
    sheds = {s["label"]: s for s in d["sheds"]}
    assert len(sheds) == 12, list(sheds)
    s1 = sheds["1"]
    assert s1["placed"] == 41400 and s1["total_dead"] == 1633 and s1["inventory"] == 18887
    assert s1["placement_date"] == "2026-09-07"
    assert sheds["10"]["placed"] == 49900
    w = [x for x in s1["days"] if x.get("weight")]
    assert w[-1]["weight"] == 2.901 and w[-1]["age"] == 42


def test_parse_feed(ctx):
    r = parse(ctx["s"], FEED)
    assert r.status_code == 200, r.text
    d = r.json()
    ctx["feed"] = d
    ents = {e["entity"]: e for e in d["entities"]}
    assert {"2604", "2603", "2602"} <= set(ents)
    e = ents["2604"]
    assert e["total_kg"] == 2170200
    assert e["by_type"] == {"Starter": 174520, "Grower": 518800, "Finisher": 914540, "Withdrawal": 562340}


def test_parse_non_mtech_pdf(ctx, tmp_path):
    p = tmp_path / "x.pdf"
    p.write_bytes(minimal_pdf("Hello this is an invoice"))
    r = parse(ctx["s"], p)
    assert r.status_code == 422
    assert "MTech" in r.json()["detail"]


def test_parse_garbage_file(ctx, tmp_path):
    p = tmp_path / "junk.pdf"
    p.write_bytes(b"not a pdf at all")
    r = parse(ctx["s"], p)
    assert r.status_code == 422
    assert "MTech" in r.json()["detail"]


def test_parse_requires_auth():
    with open(FLOCK, "rb") as f:
        r = requests.post(f"{API}/mtech/parse", files={"file": ("f.pdf", f, "application/pdf")})
    assert r.status_code == 401


# ---- apply ----
def test_apply_flock(ctx):
    s, b = ctx["s"], ctx["cur"]
    f = ctx["flock"]
    r = s.post(f"{API}/batches/{b['id']}/mtech", json={"type": "flock", "entity": f["entity"], "sheds": f["sheds"]})
    assert r.status_code == 200, r.text
    res = s.get(f"{API}/batches/{b['id']}/results").json()
    assert res["batch"]["placement_date"] == "2026-09-07"
    assert res["batch"].get("entity") == "2604"
    sheds = {x["label"]: x for x in res["sheds"]}
    assert len(sheds) == 12, list(sheds)
    assert sheds["1"]["placed"] == 41400 and sheds["1"]["inventory"] == 18887
    assert sheds["1"]["morts"] == 1633
    assert sheds["1"]["last_weight"] == 2.901 and sheds["1"]["last_weight_age"] == 42
    assert sheds["10"]["placed"] == 49900
    assert res["totals"]["placed"] == sum(x["placed"] for x in f["sheds"])
    ctx["log_count"] = len(res["logs"])


def test_reapply_flock_no_duplicates(ctx):
    s, b, f = ctx["s"], ctx["cur"], ctx["flock"]
    s.post(f"{API}/batches/{b['id']}/mtech", json={"type": "flock", "entity": f["entity"], "sheds": f["sheds"]})
    res = s.get(f"{API}/batches/{b['id']}/results").json()
    assert len(res["logs"]) == ctx["log_count"]
    assert {x["label"]: x for x in res["sheds"]}["1"]["morts"] == 1633


def test_apply_feed_and_reimport(ctx):
    s, b = ctx["s"], ctx["cur"]
    e = next(x for x in ctx["feed"]["entities"] if x["entity"] == "2604")
    s.post(f"{API}/batches/{b['id']}/feed", json={"date": "2026-09-08", "feed_type": "Starter", "kg": 1000})
    for _ in range(2):
        r = s.post(f"{API}/batches/{b['id']}/mtech", json={"type": "feed", "entity": "2604", "deliveries": e["deliveries"]})
        assert r.status_code == 200
    res = s.get(f"{API}/batches/{b['id']}/results").json()
    assert res["totals"]["feed_delivered"] == 2170200 + 1000  # manual kept, MTech replaced
    assert len(res["feeds"]) == len(e["deliveries"]) + 1
    assert {f["feed_type"] for f in res["feeds"]} >= {"Starter", "Grower", "Finisher", "Withdrawal"}


def test_apply_unknown_type(ctx):
    r = ctx["s"].post(f"{API}/batches/{ctx['cur']['id']}/mtech", json={"type": "x"})
    assert r.status_code == 400


def test_apply_other_users_batch_404(ctx):
    other = register()
    r = other.post(f"{API}/batches/{ctx['cur']['id']}/mtech", json={"type": "feed", "deliveries": []})
    assert r.status_code == 404


def test_inventory_survives_batch_put(ctx):
    """Editing the batch (ShedsTab placement save / edit dialog) should not wipe MTech inventory."""
    s, b = ctx["s"], ctx["cur"]
    res = s.get(f"{API}/batches/{b['id']}/results").json()
    bb = res["batch"]
    s.put(f"{API}/batches/{b['id']}", json={**bb, "sheds": bb["sheds"]})
    res2 = s.get(f"{API}/batches/{b['id']}/results").json()
    assert {x["label"]: x for x in res2["sheds"]}["1"]["inventory"] == 18887


# ---- overlay ----
def test_overlay_for_batch(ctx):
    s = ctx["s"]
    r = s.get(f"{API}/analytics/overlay", params={"batch_id": ctx["cur"]["id"]})
    assert r.status_code == 200
    rows = r.json()
    names = {x["name"] for x in rows}
    assert names == {"TEST_cur", "TEST_old"}, names
    cur = next(x for x in rows if x["name"] == "TEST_cur")
    assert cur["is_current"] is True
    assert not next(x for x in rows if x["name"] == "TEST_old")["is_current"]
    assert len(cur["mort"]) > 10 and cur["weight"]
    old = next(x for x in rows if x["name"] == "TEST_old")
    assert [m["age"] for m in old["mort"]] == [1, 4, 9]
    assert old["mort"][-1]["pct"] == round(245 / 40000 * 100, 2)


def test_overlay_no_batch(ctx):
    rows = ctx["s"].get(f"{API}/analytics/overlay").json()
    names = {x["name"] for x in rows}
    assert names == {"TEST_cur", "TEST_old", "TEST_otherfarm"}, names
    assert all(not x["is_current"] for x in rows)


def test_overlay_other_user_isolated(ctx):
    other = register()
    assert other.get(f"{API}/analytics/overlay").json() == []
    assert other.get(f"{API}/analytics/overlay", params={"batch_id": ctx["cur"]["id"]}).status_code == 404


def test_overlay_old_current_batch_included(ctx):
    rows = ctx["s"].get(f"{API}/analytics/overlay", params={"batch_id": ctx["ancient"]["id"]}).json()
    assert any(x["is_current"] and x["name"] == "TEST_ancient" for x in rows)
