"""Build data/<day>/shortlist.json: every open role worth considering that you haven't applied to.

Carries the roles from the last run's shortlist, applies data/<day>/day.json (closed roles, updates, new roles),
fills in the automatic ratings (senior, pay band, not local, distance), drops roles you've applied to (data/applied.json)
or that config.json rules out, and merges contract/experience facts from data/role_terms.json.

data/<day>/day.json:
{
  "closed":  {"<LinkedIn id or part of the link>": "why it's closed"},
  "updates": [{"company": "<prefix>", "role": "<prefix>", "set": {"status": "...", "link": "...", "r": {"<key>": "P"}}}],
  "new": [{"company", "role", "location", "salary", "posted", "applicants", "summary", "why", "link", "source",
           "r": {"<criterion key from config.json>": "Y" | "P" | "N", ...},
           optional "senior": true|false      (default: senior_title regex on the title),
           optional "pay_est": [lo, hi]       (thousands, when no salary is listed),
           optional "office": ["text", km] or ["text", lat, lon]   (distance from home; omit for remote roles),
           optional "not_local": "Y"|"N"}],   (default: location matches not_local_location and not local_location)
  "notes": ["line", ...]
}
Usage: python scripts/compose.py <day>
"""
import re
import sys

from common import DATA, FULL, N, Y, km_between, load_config, previous_day, read_json, rx, write_json

day = sys.argv[1]
cfg = load_config()
prev = previous_day(day)
spec = read_json(DATA / day / "day.json", {})
crit = cfg["criteria"]

jobs, closed = [], []
for j in (read_json(DATA / prev / "shortlist.json", {}).get("jobs", []) if prev else []):
    key = next((k for k in spec.get("closed", {}) if k in j["link"]), None)
    if key:
        closed.append(dict(company=j["company"], role=j["role"], why=spec["closed"][key], link=j["link"]))
        continue
    j["status"] = "Still open"
    for u in spec.get("updates", []):
        if j["company"].startswith(u["company"]) and j["role"].startswith(u["role"]):
            s = dict(u["set"])
            j["r"].update({k: FULL[v] for k, v in s.pop("r", {}).items()})
            j.update(s)
    jobs.append(j)

home = cfg["home"]
local, not_local = rx(cfg.get("local_location")), rx(cfg.get("not_local_location"))
senior_rx, not_senior_rx = rx(cfg.get("senior_title")), rx(cfg.get("not_senior_title"))
pay_rx = re.compile(re.escape(cfg.get("currency", "EUR")) + r"\s*([\d.]+)K\s*-\s*([\d.]+)K", re.I)
lo_band, hi_band = cfg["pay_band_k"]
for n in spec.get("new", []):
    j = dict.fromkeys(("location", "salary", "posted", "applicants", "summary", "why", "source"), "")
    j.update({k: v for k, v in n.items() if k not in ("senior", "pay_est", "office", "not_local", "r")})
    j["r"] = {c["key"]: FULL[n.get("r", {}).get(c["key"], c.get("default", "N"))] for c in crit}
    j["status"] = "New today" if str(n.get("posted", ""))[:10] == day else "New"
    j["senior"] = Y if n.get("senior", bool(senior_rx.search(j["role"]) and not not_senior_rx.search(j["role"]))) else N
    m = pay_rx.search(j.get("salary", ""))
    lo, hi = (float(m.group(1)), float(m.group(2))) if m else (n.get("pay_est") or (None, None))
    if not m and "pay_est" in n:
        j["salary"] = f"est. {cfg.get('currency', 'EUR')} {lo:g}K-{hi:g}K"
    j["pay_band"] = Y if lo is not None and lo <= hi_band and hi >= lo_band else N
    office = n.get("office")
    if office:
        j["office"] = office[0]
        j["km"] = office[1] if len(office) == 2 else km_between(home["lat"], home["lon"], office[1], office[2])
    else:
        j["office"], j["km"] = "", None
    loc = j.get("location", "")
    j["not_local"] = FULL[n["not_local"]] if "not_local" in n else (Y if not_local.search(loc) and not local.search(loc) else N)
    jobs.append(j)

dropped = {"applied": [], "ruled out": []}
applied = read_json(DATA / "applied.json", {"applied": []})["applied"]
pats = [m.lower().split("|") for a in applied for m in a["match"]]
excl_co = rx(cfg["screen"].get("exclude_companies"))
drop_keys = [c["key"] for c in crit if c.get("drop_if_yes")]
for j in list(jobs):
    name = (j["company"] + " | " + j["role"]).lower()
    if any(all(p in name for p in pat) for pat in pats):
        dropped["applied"].append(j)
    elif excl_co.search(j["company"]) or any(j["r"].get(k) == Y for k in drop_keys):
        dropped["ruled out"].append(j)
    else:
        continue
    jobs.remove(j)

terms = read_json(DATA / "role_terms.json", {})
for j in jobs:
    t = terms.get(j["link"], {})
    for k in ("contract", "main_years", "software_years", "hard_minimum"):
        j[k] = t.get(k, "")
missing = [f"{j['company']} | {j['role']}" for j in jobs if j["link"] not in terms]

notes = list(spec.get("notes", []))
if dropped["ruled out"]:
    notes.append("- Left out by your rules: " + "; ".join(f"{j['company']} - {j['role']}" for j in dropped["ruled out"]))
notes.append("- Already applied (not shown): " + "; ".join(f"{a['company']} - {a['role']}" for a in applied))
write_json(DATA / day / "shortlist.json", dict(compiled=day, jobs=jobs, closed=closed, notes=notes))

for why, js in dropped.items():
    for j in js:
        print(f"dropped ({why}): {j['company']} | {j['role']}")
if missing:
    print("no role_terms.json entry yet (contract/experience columns blank):", "; ".join(missing))
print(f"{len(jobs)} roles, {len(closed)} closed, {sum(j['status'].startswith('New') for j in jobs)} new, "
      f"carried from {prev or 'nothing (first run)'}")
