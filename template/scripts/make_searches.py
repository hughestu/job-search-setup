"""Write one Bright Data input file per LinkedIn search in config.json to data/search_inputs/.

Run after editing the "linkedin" part of config.json.
Usage: python scripts/make_searches.py
"""
import shutil

from common import DATA, load_config, write_json

cfg = load_config()["linkedin"]
out = DATA / "search_inputs"
shutil.rmtree(out, ignore_errors=True)
for s in cfg["searches"]:
    write_json(out / f"{s['name']}.json", [{
        "location": s["location"], "keyword": s["keyword"], "country": s.get("country", cfg["country"]),
        "time_range": s.get("time_range", cfg.get("time_range", "Past week")),
        "job_type": "",  # never filter on job type: Bright Data silently drops every non-matching role
        "experience_level": s.get("experience_level", ""), "remote": s.get("remote", ""),
        "company": "", "location_radius": "",
    }])
print(f"wrote {len(cfg['searches'])} search inputs to {out}")
