"""Compare today's company job boards with the last run, and write the LinkedIn re-check input.

Prints board postings that are new since the last run and mention every "required" pattern in config.json and
pass its title exclusions (read these; the rest are only counted), flags roles on the current list whose board
posting has gone (probably closed), and writes data/<day>/recheck_input.json with the LinkedIn links of every role on
the current list, for run_searches.py to re-check.

Usage: python scripts/diff_boards.py <day>
"""
import sys

from common import DATA, linkedin_id, load_config, previous_day, read_json, rx, write_json

day = sys.argv[1]
prev = previous_day(day)


def boards(d):
    return {j["url"].lower(): j for j in read_json(DATA / d / "boards.json", [])} if d else {}


old, new = boards(prev), boards(day)
added = [j for u, j in new.items() if u not in old]
sc = load_config()["screen"]
required = [rx(p) for p in sc["required"].values()]
excl_title, keep_title = rx(sc.get("exclude_titles")), rx(sc.get("keep_titles_anyway"))
match = [j for j in added if all(r.search(j["title"] + " " + j["description"]) for r in required)
         and (keep_title.search(j["title"]) or not excl_title.search(j["title"]))]
print(f"NEW board postings since {prev or 'the start'}: {len(added)}, of which {len(match)} pass the title "
      f"exclusions and mention every required pattern:")
for j in match:
    print(f"  {j['company']} | {j['title']} | {j['location'][:60]} | {j['posted']} | {j['url']}")

jobs = read_json(DATA / prev / "shortlist.json", {}).get("jobs", []) if prev else []
for j in jobs:
    if j["link"].lower() in old and j["link"].lower() not in new:
        print(f"LISTED BOARD ROLE MISSING (probably closed): {j['company']} | {j['role']} | {j['link']}")

urls = [{"url": f"https://www.linkedin.com/jobs/view/{linkedin_id(j['link'])}/"} for j in jobs if linkedin_id(j["link"])]
write_json(DATA / day / "recheck_input.json", urls)
print(f"wrote recheck_input.json with {len(urls)} LinkedIn links to re-check")
