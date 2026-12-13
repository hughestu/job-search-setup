"""Print the sentences in each job ad about contract terms and years of experience, so data/role_terms.json can be
filled in (compose.py copies those values into the spreadsheet's Contract and years columns).

data/role_terms.json maps a role's link to:
  {"contract": "Yes" | "Fixed-term (12 months)" | "",   (blank = permanent)
   "main_years": "3+" | "",              (years of your main skill the ad asks for; blank if it gives none)
   "software_years": "5+ (backend)" | "", (years of general experience asked for, with a short qualifier if needed)
   "hard_minimum": "Yes" | "No" | "Partly" | ""}
      Yes = worded as a requirement (required, minimum, basic qualifications, must, at least, you'll need)
      No  = softened (ideally, you might thrive if, what we're looking for, desired, approximately)

Usage:
  python scripts/role_terms.py <day>          roles in data/<day>/day.json "new" and the last shortlist with no entry yet
  python scripts/role_terms.py <day> all      every role
"""
import json
import re
import sys

from common import DATA, linkedin_id, plain, previous_day, read_json

day = sys.argv[1]
everything = len(sys.argv) > 2 and sys.argv[2] == "all"
terms = read_json(DATA / "role_terms.json", {})

desc, etype = {}, {}
for f in DATA.rglob("*.results.json"):
    try:
        rows = json.loads(f.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        continue
    for r in rows if isinstance(rows, list) else []:
        if isinstance(r, dict) and r.get("job_posting_id") and r.get("job_summary"):
            desc[str(r["job_posting_id"])] = plain(r.get("job_description_formatted") or r["job_summary"])
            etype[str(r["job_posting_id"])] = r.get("job_employment_type") or ""
for f in DATA.rglob("boards.json"):
    for r in json.loads(f.read_text(encoding="utf-8")):
        desc[r["url"].lower()] = r.get("description", "")

prev = previous_day(day)
roles = [(j["company"], j["role"], j["link"]) for j in (read_json(DATA / prev / "shortlist.json", {}).get("jobs", []) if prev else [])]
roles += [(j["company"], j["role"], j["link"]) for j in read_json(DATA / day / "day.json", {}).get("new", [])]

YEARS = re.compile(r"\b(?:\d{1,2}|one|two|three|four|five|six|seven|eight|ten|several)\s*\+?\s*"
                   r"(?:(?:-|–|to)\s*\d{1,2}\s*\+?\s*)?(?:years?|yrs)\b", re.I)
CONTRACT = re.compile(r"\b(contract (?:role|position|basis|rate)|\d+[- ]month contract|day rate|per day|/day|"
                      r"freelance|fixed[- ]term|maternity cover|contractor)\b", re.I)


def around(text, m, before=110, after=120):
    return re.sub(r"\s+", " ", text[max(0, m.start() - before):m.end() + after]).strip()


for company, role, link in roles:
    if link in terms and not everything:
        continue
    jid = linkedin_id(link)
    text = desc.get(jid) if jid else desc.get(link.lower(), "")
    print(f"=== {company} | {role}\n    {link}   type: {etype.get(jid, '?')}   ad cached: {'yes' if text else 'NO'}")
    for m in list(YEARS.finditer(text or ""))[:6]:
        print("    years:", around(text, m))
    for m in list(CONTRACT.finditer(text or ""))[:2]:
        print("    contract:", around(text, m, 60, 60))
