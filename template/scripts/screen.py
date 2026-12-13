"""Screen one day's LinkedIn results: merge and de-duplicate them, drop roles seen on earlier runs and excluded
companies/titles, and split the rest into roles whose description matches every "required" pattern in config.json
(read these) and roles that don't (skim these: good roles sometimes never name the obvious keyword).
Also prints the re-check of roles already on the list (dead_page = closed).

Usage:
  python scripts/screen.py <day>
  python scripts/screen.py <day> show <job_id> [<job_id> ...]   print full descriptions
"""
import json
import re
import sys

from common import DATA, load_config, plain, read_json, run_days, rx, write_json

day = sys.argv[1]
cfg = load_config()
sc = cfg["screen"]
folder = DATA / day / "linkedin"

raw = {}
for f in sorted(folder.glob("*.results.json")):
    try:
        rows = json.loads(f.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        print(f"{f.name}: unreadable, skipped")
        continue
    for d in rows if isinstance(rows, list) else []:
        if isinstance(d, dict) and d.get("job_posting_id") and not d.get("error"):
            jid = str(d["job_posting_id"])
            raw.setdefault(jid, dict(d, _searches=[]))["_searches"].append(f.name.split(".")[0])


def desc(d):
    return plain(d.get("job_description_formatted") or d.get("job_summary"))


if len(sys.argv) > 2 and sys.argv[2] == "show":
    for jid in sys.argv[3:]:
        d = raw.get(jid)
        if not d:
            print(f"===== {jid}: not in today's results")
            continue
        print(f"===== {jid} | {d.get('company_name')} | {d.get('job_title')} | {d.get('job_location')} | "
              f"{str(d.get('job_posted_date'))[:10]} | {d.get('job_employment_type')} | "
              f"apps {d.get('job_num_applicants')} | {d.get('job_base_pay_range') or ''}")
        print(desc(d)[:5000])
    sys.exit()

screened = [dict(id=jid, title=d.get("job_title"), company=d.get("company_name"), location=d.get("job_location"),
                 posted=str(d.get("job_posted_date") or "")[:10], type=d.get("job_employment_type"),
                 applicants=d.get("job_num_applicants"), pay=d.get("job_base_pay_range"), searches=d["_searches"])
            for jid, d in raw.items()]
write_json(folder / "screened.json", screened)

seen = set()
for other_day in run_days():
    if other_day != day:
        seen |= {str(o["id"]) for o in read_json(DATA / other_day / "linkedin" / "screened.json", [])}

excl_co, excl_title, keep_title = rx(sc.get("exclude_companies")), rx(sc.get("exclude_titles")), rx(sc.get("keep_titles_anyway"))
required = {name: rx(p) for name, p in sc["required"].items()}
eligibility = {s["name"] for s in cfg["linkedin"]["searches"] if s.get("check_eligibility")}
local = rx(cfg.get("local_location"))

passing, failing = [], []
for o in screened:
    if o["id"] in seen or excl_co.search(o["company"] or ""):
        continue
    if excl_title.search(o["title"] or "") and not keep_title.search(o["title"] or ""):
        continue
    text = desc(raw[o["id"]])
    missing = [name for name, r in required.items() if not r.search(text)]
    o["missing"] = missing
    if o["searches"][0] in eligibility:
        o["eligibility"] = sorted({m.group(0).lower() for m in re.finditer(local.pattern + r"|remote[^.]{0,40}", text, re.I)})[:5]
    (failing if missing else passing).append(o)

print(f"{len(screened)} unique jobs, {len(passing) + len(failing)} not seen before (after exclusions), "
      f"{len(passing)} match every required pattern ({', '.join(required)})")
for o in passing:
    extra = f"  eligibility: {o['eligibility']}" if "eligibility" in o else ""
    print(f"  {o['id']} | {o['company']} | {o['title']} | {(o['location'] or '')[:30]} | {o['posted']} | "
          f"{o['type'] or ''} | apps {o['applicants']} | {o['pay'] or ''}{extra}")
print("--- not seen before, but missing a required pattern (skim the titles)")
for o in failing:
    if o["searches"][0] not in eligibility:
        print(f"  {o['id']} | {o['company']} | {o['title']} | {(o['location'] or '')[:30]} | missing {', '.join(o['missing'])}")

rc = read_json(DATA / day / "recheck.results.json")
if rc:
    print("--- re-check of LinkedIn roles already on the list")
    for d in rc:
        m = re.search(r"(\d{8,12})", json.dumps(d.get("input") or d.get("url") or ""))
        status = "CLOSED" if d.get("error") else "open"
        print(f"  {m.group(1) if m else '?'} | {status} | {d.get('job_title') or ''} | apps {d.get('job_num_applicants')}")
