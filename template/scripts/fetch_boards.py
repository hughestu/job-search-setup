"""Pull open roles from companies' public job-board feeds (Ashby, Greenhouse, Workable, Lever).

Reads the company list ("boards") and the location / title filters from config.json, keeps roles you could do from
where you live (board_location_keep, or remote with one of board_remote_regions named), and writes them with plain-text descriptions to data/<day>/boards.json.

Usage:
  python scripts/fetch_boards.py <day>
  python scripts/fetch_boards.py probe <slug> [<slug> ...]   which board system (if any) a company slug is on
"""
import datetime
import json
import sys
import urllib.parse
import urllib.request

from common import DATA, load_config, plain, rx, write_json

FEEDS = {
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{}?includeCompensation=true",
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{}/jobs?content=true",
    "workable": "https://apply.workable.com/api/v1/widget/accounts/{}?details=true",
    "lever": "https://api.lever.co/v0/postings/{}?mode=json",
}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "job-board-reader/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def postings(system, slug):
    """Yield (title, location, salary, posted, url, description) for one company board."""
    d = get(FEEDS[system].format(urllib.parse.quote(slug)))
    if system == "ashby":
        for j in d.get("jobs", []):
            loc = ", ".join([j.get("location") or ""] + [s.get("location", "") for s in j.get("secondaryLocations") or []])
            loc += " (remote)" if j.get("isRemote") else ""
            comp = (j.get("compensation") or {}).get("compensationTierSummary") or ""
            yield j["title"], loc, comp, (j.get("publishedAt") or "")[:10], j.get("jobUrl"), plain(j.get("descriptionHtml"))
    elif system == "greenhouse":
        for j in d.get("jobs", []):
            loc = (j.get("location") or {}).get("name", "") + " " + " ".join(o.get("name", "") for o in j.get("offices") or [])
            yield (j["title"], loc.strip(), "", (j.get("first_published") or j.get("updated_at") or "")[:10],
                   j.get("absolute_url"), plain(j.get("content")))
    elif system == "workable":
        for j in d.get("jobs", []):
            loc = ", ".join(filter(None, [j.get("city"), j.get("country")]
                                   + [f"{l.get('city', '')} {l.get('country', '')}" for l in j.get("locations") or []]))
            loc += " (remote)" if j.get("telecommuting") else ""
            yield (j["title"], loc, "", (j.get("published_on") or j.get("created_at") or "")[:10],
                   j.get("url") or j.get("shortlink"), plain(j.get("description")))
    else:
        for j in d:
            cats = j.get("categories") or {}
            loc = ", ".join([cats.get("location") or ""] + (cats.get("allLocations") or []))
            loc += " (remote)" if j.get("workplaceType") == "remote" else ""
            desc = (j.get("descriptionPlain") or "") + "\n" + "\n".join(
                f"{l.get('text', '')}\n{plain(l.get('content'))}" for l in j.get("lists") or [])
            ts = j.get("createdAt")
            posted = datetime.datetime.fromtimestamp(ts / 1000).strftime("%Y-%m-%d") if ts else ""
            yield j["text"], loc, "", posted, j.get("hostedUrl"), desc


if len(sys.argv) > 1 and sys.argv[1] == "probe":
    for slug in sys.argv[2:]:
        found = []
        for system in FEEDS:
            try:
                n = len(list(postings(system, slug)))
                found.append(f"{system} ({n} open roles)")
            except Exception:
                pass
        print(f"{slug:25} {', '.join(found) or 'not found on Ashby, Greenhouse, Workable or Lever'}")
    sys.exit()

cfg = load_config()
loc_keep, loc_drop = rx(cfg["board_location_keep"]), rx(cfg["board_location_drop"])
regions, remote = rx(cfg.get("board_remote_regions")), rx(r"remote")
title_keep, title_drop = rx(cfg["board_title_keep"]), rx(cfg["board_title_drop"])


def place_ok(loc):
    """Based where you live, or remote with a region you can work from named (a bare 'remote' is often US-only)."""
    loc = loc or ""
    return not loc_drop.search(loc) and bool(loc_keep.search(loc) or (remote.search(loc) and regions.search(loc)))
jobs, summary = [], {}
for system, slugs in cfg.get("boards", {}).items():
    for slug in slugs:
        try:
            kept = total = 0
            for title, loc, salary, posted, url, desc in postings(system, slug):
                total += 1
                if place_ok(loc) and title_keep.search(title or "") and not title_drop.search(title or ""):
                    jobs.append(dict(company=slug, title=title, location=loc, salary=salary, posted=posted,
                                     url=url, source=system.capitalize(), description=desc))
                    kept += 1
            summary[slug] = f"{kept} kept of {total}"
        except Exception as e:
            summary[slug] = f"error ({e}); check the slug with: python scripts/fetch_boards.py probe {slug}"

write_json(DATA / sys.argv[1] / "boards.json", jobs)
for k, v in summary.items():
    print(f"{k:25} {v}")
print("total kept:", len(jobs))
