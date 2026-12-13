"""Run every LinkedIn search in data/search_inputs through Bright Data, plus the URL re-check of roles already on the
list (data/<day>/recheck_input.json, written by diff_boards.py). Runs them in parallel, waits, re-fetches any result
that came back before Bright Data had finished, and prints a summary. Takes 5-15 minutes: run it in the background.

Usage: python scripts/run_searches.py <day> [limit_per_search]
"""
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from common import DATA, DATASET, load_config

day = sys.argv[1]
limit = sys.argv[2] if len(sys.argv) > 2 else str(load_config()["linkedin"].get("limit_per_search", 40))
bdata = shutil.which("bdata") or shutil.which("brightdata")
if not bdata:
    raise SystemExit("Bright Data CLI not found: npm install -g @brightdata/cli, then bdata login")

out = DATA / day / "linkedin"
out.mkdir(parents=True, exist_ok=True)
inputs = sorted((DATA / "search_inputs").glob("*.json"))
if not inputs:
    raise SystemExit("no search inputs: run python scripts/make_searches.py")


def run(args, cwd, log, result):
    with open(log, "w", encoding="utf-8") as fh:
        subprocess.run([bdata, "pipelines", "run", DATASET, *args, "--timeout", "900", "-o", str(result)],
                       cwd=cwd, stdout=fh, stderr=subprocess.STDOUT)
    return refetch(log, result)


def refetch(log, result):
    """Bright Data sometimes hands back 'snapshot not ready' instead of records; fetch the snapshot again."""
    head = result.read_text(encoding="utf-8", errors="ignore")[:300] if result.exists() else ""
    if head.strip() and "not ready" not in head and "closing" not in head:
        return f"{result.name}: ok"
    m = re.search(r"sd_[a-z0-9]+", log.read_text(encoding="utf-8", errors="ignore"))
    if not m:
        return f"{result.name}: FAILED, see {log.name}"
    subprocess.run([bdata, "pipelines", "results", m.group(0), "-o", str(result)],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return f"{result.name}: re-fetched ({m.group(0)})"


jobs = []
for f in inputs:
    shutil.copy(f, out / f.name)
    jobs.append((["discover_by_keyword", "--input", f"@{f.name}", "--limit-per-input", limit], out,
                 out / f"{f.stem}.log", out / f"{f.stem}.results.json"))
recheck = DATA / day / "recheck_input.json"
if recheck.exists() and json.loads(recheck.read_text(encoding="utf-8")):
    jobs.append((["collect_by_url", "--input", "@recheck_input.json"], DATA / day,
                 DATA / day / "recheck.log", DATA / day / "recheck.results.json"))

with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
    for line in pool.map(lambda j: run(*j), jobs):
        print(line)
print(f"searches finished: {len(list(out.glob('*.results.json')))} result files in data/{day}/linkedin")
