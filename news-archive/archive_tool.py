#!/usr/bin/env python3
"""Market Desk news archive helper. Run from the repo root.

  python3 news-archive/archive_tool.py stats   # measure every report, write sizes + totals into index.json
  python3 news-archive/archive_tool.py plan    # print (JSON) which reports must be condensed now, per the policy

The policy lives in news-archive/index.json ("policy") and is shared with the app,
so the app's storage meter and "next condense" preview follow the same rules.

How condensing is decided:
  used = total bytes of all report files.  ratio = used / budgetBytes.
  The first tier whose upTo >= ratio sets the age limits (days after a period ends):
    d2w  daily  -> weekly   (complete Mon-Sun weeks only)
    w2m  weekly -> monthly  (complete calendar months only)
    m2y  monthly-> yearly   (complete calendar years only)
  The newest keepDailyDays days are never condensed, whatever the storage.
"""
import json, os, sys, datetime as dt

ROOT = os.path.dirname(os.path.abspath(__file__))
IDX = os.path.join(ROOT, "index.json")
DEFAULT_POLICY = {
    "budgetBytes": 5 * 1024 * 1024,
    "keepDailyDays": 7,
    "tiers": [
        {"name": "Relaxed", "upTo": 0.5, "d2w": 30, "w2m": 182, "m2y": 1095},
        {"name": "Tight", "upTo": 0.8, "d2w": 14, "w2m": 91, "m2y": 730},
        {"name": "Urgent", "upTo": 1e9, "d2w": 7, "w2m": 31, "m2y": 365},
    ],
}


def load():
    with open(IDX, encoding="utf-8") as f:
        ix = json.load(f)
    if not isinstance(ix.get("policy"), dict) or "tiers" not in ix["policy"]:
        ix["policy"] = DEFAULT_POLICY
    ix.setdefault("log", [])
    return ix


def fpath(r):
    return os.path.join(os.path.dirname(ROOT), r["path"])


def d(s):
    return dt.date.fromisoformat(s[:10])


def stats(ix):
    total = 0
    by = {}
    for r in ix["reports"]:
        p = fpath(r)
        r["bytes"] = os.path.getsize(p) if os.path.exists(p) else 0
        total += r["bytes"]
        b = by.setdefault(r["type"], {"count": 0, "bytes": 0})
        b["count"] += 1
        b["bytes"] += r["bytes"]
    pol = ix["policy"]
    ratio = total / pol["budgetBytes"]
    tier = next((t for t in pol["tiers"] if ratio <= t["upTo"]), pol["tiers"][-1])
    ix["storage"] = {
        "bytes": total,
        "budgetBytes": pol["budgetBytes"],
        "ratio": round(ratio, 5),
        "tier": tier["name"],
        "byType": by,
        "measured": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    return ix


def plan(ix, today=None):
    today = today or dt.date.today()
    pol = ix["policy"]
    st = stats(ix)["storage"]
    tier = next(t for t in pol["tiers"] if t["name"] == st["tier"])
    keep = pol["keepDailyDays"]
    due = []
    # daily -> weekly
    weeks = {}
    for r in ix["reports"]:
        if r["type"] == "daily":
            s = d(r["start"])
            mon = s - dt.timedelta(days=s.weekday())
            weeks.setdefault(mon, []).append(r)
    for mon, L in sorted(weeks.items()):
        end = mon + dt.timedelta(days=6)
        if (today - end).days >= max(tier["d2w"], keep):
            y, w, _ = mon.isocalendar()
            due.append({"merge": "daily->weekly", "id": f"{y}-W{w:02d}", "start": mon.isoformat(), "end": end.isoformat(),
                        "out": f"news-archive/{mon:%Y}/{mon:%m}/{y}-W{w:02d}-weekly.md",
                        "inputs": [r["path"] for r in sorted(L, key=lambda r: r["start"])]})
    # weekly -> monthly
    months = {}
    for r in ix["reports"]:
        if r["type"] == "weekly":
            s = d(r["start"])
            months.setdefault((s.year, s.month), []).append(r)
    for (y, m), L in sorted(months.items()):
        last = (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1))
        if (today - last).days >= tier["w2m"]:
            due.append({"merge": "weekly->monthly", "id": f"{y}-{m:02d}", "start": f"{y}-{m:02d}-01", "end": last.isoformat(),
                        "out": f"news-archive/{y}/{m:02d}/{y}-{m:02d}-monthly.md",
                        "inputs": [r["path"] for r in sorted(L, key=lambda r: r["start"])]})
    # monthly -> yearly
    years = {}
    for r in ix["reports"]:
        if r["type"] == "monthly":
            years.setdefault(d(r["start"]).year, []).append(r)
    for y, L in sorted(years.items()):
        if (today - dt.date(y, 12, 31)).days >= tier["m2y"]:
            due.append({"merge": "monthly->yearly", "id": str(y), "start": f"{y}-01-01", "end": f"{y}-12-31",
                        "out": f"news-archive/{y}/{y}-yearly.md",
                        "inputs": [r["path"] for r in sorted(L, key=lambda r: r["start"])]})
    return {"storage": st, "tier": tier, "due": due}


def save(ix):
    ix["reports"].sort(key=lambda r: r.get("start", r["id"]), reverse=True)
    ix["log"] = ix["log"][:30]
    with open(IDX, "w", encoding="utf-8") as f:
        json.dump(ix, f, indent=1, ensure_ascii=False)
        f.write("\n")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "stats"
    ix = load()
    if cmd == "plan":
        print(json.dumps(plan(ix), indent=1))
    else:
        save(stats(ix))
        print(json.dumps(ix["storage"], indent=1))
