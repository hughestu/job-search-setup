"""Shared helpers: project paths, config, day folders and small text utilities."""
import html
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DATASET = "gd_lpfll7v5hcqtkxl6l"  # Bright Data: LinkedIn job listings
Y, P, N = "Yes", "Partial", "No"
FULL = {"Y": Y, "P": P, "N": N, Y: Y, P: P, N: N}


def load_config():
    path = ROOT / "config.json"
    if not path.exists():
        raise SystemExit("config.json is missing: run the job-search-setup skill, or copy config.example.json")
    return json.loads(path.read_text(encoding="utf-8"))


def rx(pattern):
    """Case-insensitive regex; an empty pattern matches nothing."""
    return re.compile(pattern or r"(?!x)x", re.I)


def read_json(path, default=None):
    path = Path(path)
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=1, ensure_ascii=False, default=str), encoding="utf-8")


def run_days():
    """Main run folders (YYYY-MM-DD), oldest first."""
    return sorted(p.name for p in DATA.glob("20??-??-??") if p.is_dir())


def previous_day(day):
    """The last run before `day` that produced a shortlist, or None on the first run."""
    done = [d for d in run_days() if d < day and (DATA / d / "shortlist.json").exists()]
    return done[-1] if done else None


def plain(text):
    text = html.unescape(str(text or ""))
    text = re.sub(r"<(br|/p|/li|/h\d)[^>]*>", "\n", text)
    text = re.sub(r"<li[^>]*>", "- ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"[ \t]+", " ", html.unescape(text)).strip()


def km_between(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return round(2 * r * math.asin(math.sqrt(a)), 1)


def linkedin_id(link):
    m = re.search(r"linkedin\.com/jobs/view/(?:[^/?]*-)?(\d{8,12})", link or "")
    return m.group(1) if m else None
