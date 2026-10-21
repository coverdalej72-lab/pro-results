import io
import re

import pdfplumber

DATE = r"(\d{1,2})/(\d{1,2})/(\d{4})"
NUM = re.compile(r"^-?[\d,]+(\.\d+)?$")


def iso(d: str) -> str:
    day, mon, yr = re.match(DATE, d).groups()
    return f"{yr}-{int(mon):02d}-{int(day):02d}"


def to_num(t: str) -> float:
    return float(t.replace(",", ""))


def pdf_text(data: bytes) -> list:
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        return [(p.extract_text() or "") for p in pdf.pages]


def parse_flock_row(rest: list):
    nums = [t for t in rest if NUM.match(t)]
    k = next((i for i, t in enumerate(nums) if "." in t), None)
    if k is None:
        return 0, 0, None
    pre = [int(to_num(t)) for t in nums[:k]]
    post = nums[k + 1:]
    if len(pre) >= 3:
        morts, culls = pre[0], pre[1]
    elif len(pre) == 2:
        morts, culls = (pre[0], 0) if pre[0] == pre[1] else (pre[0], pre[1] - pre[0])
    elif len(pre) == 1:
        morts, culls = pre[0], 0
    else:
        morts, culls = 0, 0
    weight = next((to_num(t) for t in post if re.match(r"^\d+\.\d{3}$", t)), None)
    return morts, culls, weight


def parse_flock(pages: list):
    entity, sheds = None, {}
    cur = None
    for text in pages:
        for line in text.splitlines():
            m = re.search(r"Entity:\s*(\d+)\s+Shed:\s*(\S+)", line)
            if m:
                entity = m.group(1)
                label = str(int(m.group(2))) if m.group(2).isdigit() else m.group(2)
                cur = sheds.setdefault(label, {"label": label, "placed": 0, "inventory": None, "days": []})
                continue
            if cur is None:
                continue
            m = re.search(r"Placed/Transferred In:\s*([\d,]+)\s*/\s*([\d,]+)", line)
            if m:
                cur["placed"] = int(to_num(m.group(1)) + to_num(m.group(2)))
                continue
            m = re.search(r"Current Inventory:\s*([\d,]+)", line)
            if m:
                cur["inventory"] = int(to_num(m.group(1)))
                continue
            m = re.match(rf"^{DATE}\s+(\w+)\s+(\d+)\s*(.*)$", line)
            if m:
                date = iso(line.split()[0])
                age = int(m.group(5))
                morts, culls, weight = parse_flock_row(m.group(6).split())
                cur["days"].append({"date": date, "age": age, "morts": morts, "culls": culls, "weight": weight})
    out = []
    for s in sheds.values():
        merged = {}
        for d in s["days"]:
            x = merged.setdefault(d["date"], {**d, "morts": 0, "culls": 0})
            x["morts"] += d["morts"]
            x["culls"] += d["culls"]
            if d["weight"]:
                x["weight"] = d["weight"]
        s["days"] = sorted(merged.values(), key=lambda d: d["date"])
        zero = [d["date"] for d in s["days"] if d["age"] == 0]
        s["placement_date"] = zero[0] if zero else (s["days"][0]["date"] if s["days"] else None)
        s["total_dead"] = sum(d["morts"] + d["culls"] for d in s["days"])
        out.append(s)
    out.sort(key=lambda s: int(s["label"]) if s["label"].isdigit() else 999)
    return {"type": "flock", "entity": entity, "sheds": out}


def feed_type(label: str) -> str:
    low = label.lower()
    for k, v in (("start", "Starter"), ("grow", "Grower"), ("finish", "Finisher"), ("withdr", "Withdrawal")):
        if k in low:
            return v
    return label.strip()


def parse_feed(pages: list):
    entities = {}
    entity, pending = None, []
    row = re.compile(rf"^{DATE}\s+(\S+)\s+(\S+)\s+(.+?)\s+(-?[\d,]+)\s+(\w+)\b")
    for text in pages:
        for line in text.splitlines():
            m = re.search(r"Entity:\s*(\d+)", line)
            if m and line.strip().startswith("Farm:"):
                entity = m.group(1)
                entities.setdefault(entity, [])
                continue
            m = re.match(r"^\d+\s+(.+?)\s+Total\s+-?[\d,]+", line)
            if m and entity:
                for r in pending:
                    r["feed_type"] = feed_type(m.group(1))
                entities[entity] += pending
                pending = []
                continue
            m = row.match(line)
            if m and entity:
                pending.append({"date": iso(line.split()[0]), "ref": m.group(4), "formula": m.group(5),
                                "trans_type": m.group(6), "kg": to_num(m.group(7)), "status": m.group(8),
                                "feed_type": m.group(5)})
    if pending and entity:
        entities[entity] += pending
    out = []
    for e, rows in entities.items():
        totals = {}
        for r in rows:
            totals[r["feed_type"]] = totals.get(r["feed_type"], 0) + r["kg"]
        out.append({"entity": e, "deliveries": rows, "total_kg": sum(r["kg"] for r in rows), "by_type": totals,
                    "first_date": min((r["date"] for r in rows), default=None),
                    "last_date": max((r["date"] for r in rows), default=None)})
    out.sort(key=lambda x: x["entity"], reverse=True)
    return {"type": "feed", "entities": out}


def parse_pickup(pages: list):
    row = re.compile(rf"^{DATE}\s+\S+?-(\d+)-(\S+)\s+\S+\s+\S+\s+(\d+)\s+([\d,]+)\s+([\d,.]+)")
    groups = {}
    for text in pages:
        for line in text.splitlines():
            m = row.match(line.strip())
            if not m:
                continue
            date = iso(line.split()[0])
            entity, shed = m.group(4), m.group(5)
            shed = str(int(shed)) if shed.isdigit() else shed
            g = groups.setdefault((entity, date, shed), {"entity": entity, "date": date, "shed": shed,
                                                          "age": max(int(m.group(6)) - 1, 0), "birds": 0, "total_kg": 0.0, "loads": 0})
            g["birds"] += int(to_num(m.group(7)))
            g["total_kg"] += to_num(m.group(8))
            g["loads"] += 1
    rows = sorted(groups.values(), key=lambda g: (g["date"], int(g["shed"]) if g["shed"].isdigit() else 999))
    for g in rows:
        g["actual"] = round(g["total_kg"] / g["birds"], 2) if g["birds"] else None
    entities = sorted({g["entity"] for g in rows}, reverse=True)
    return {"type": "pickup", "entities": entities, "rows": rows}


def parse_mtech(data: bytes):
    pages = pdf_text(data)
    head = " ".join(pages[:1])
    if "Grower Pickup Report" in head:
        return parse_pickup(pages)
    if "Flock Record Card" in head:
        return parse_flock(pages)
    if "Feed Transactions" in head:
        return parse_feed(pages)
    return {"type": "unknown"}
