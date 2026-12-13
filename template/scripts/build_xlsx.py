"""Build the ranked spreadsheet from data/<day>/shortlist.json.

The Fit score is a live Excel formula: each rating column (Yes / Partial / No) looks up its points on the Scoring
tab, plus the distance bonus. Change a rating or a weight in Excel and the score updates.

Usage: python scripts/build_xlsx.py <day>        -> Jobs_<day>.xlsx in the project folder
"""
import sys

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation

from common import DATA, FULL, N, P, ROOT, Y, load_config, read_json

day = sys.argv[1]
cfg = load_config()
data = read_json(DATA / day / "shortlist.json")
if data is None:
    raise SystemExit(f"no data/{day}/shortlist.json: run scripts/compose.py {day} first")
jobs = data["jobs"]
skill = cfg.get("main_skill", "Main skill")

# Rating columns: config criteria, then the automatic ones. Each has Yes / Partial / No points.
RATINGS = []
for c in cfg["criteria"]:
    pts = dict(cfg["points"][c["kind"]], **c.get("points", {}))
    RATINGS.append(dict(key=c["key"], label=c["label"], kind=c["kind"], default=FULL[c.get("default", "N")],
                        pts={Y: pts["Y"], P: pts["P"], N: pts["N"]}, auto=False))
for key, a in cfg.get("auto_criteria", {}).items():
    RATINGS.append(dict(key=key, label=a["label"], kind="avoid" if a["yes"] < 0 else "nice", default=N,
                        pts={Y: a["yes"], P: a["yes"] / 2, N: 0}, auto=True))


def rating(j, r):
    return j.get(r["key"], N) if r["auto"] else j["r"].get(r["key"], r["default"])


def score(j):
    s = sum(r["pts"][rating(j, r)] for r in RATINGS)
    km = j.get("km")
    return s + (cfg.get("near_bonus", 0) if isinstance(km, (int, float)) and km <= cfg["home"]["near_km"] else 0)


jobs.sort(key=score, reverse=True)

COLS = ([("Rank", 6), ("Fit score", 8), ("Status", 11), ("Company", 22), ("Role", 32), ("Location", 24),
         ("Office", 22), ("km from home", 9), ("Pay (listed or est.)", 18), ("Contract", 11), ("Posted", 12),
         ("Applicants", 10), (f"{skill} years asked", 13), ("Software years asked", 16),
         ("Years a hard minimum?", 13), ("What the job is", 55), ("Why it fits / caveats", 55)]
        + [(r["label"], 11) for r in RATINGS] + [("Link", 36), ("Source", 22)])
C = {h: i for i, (h, _) in enumerate(COLS, start=1)}
R0 = C[RATINGS[0]["label"]]

FONT = "Arial"
thin = Side(style="thin", color="D0D0D0")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
FILLS = {"must": "7B2C2C", "nice": "2E5E3E", "avoid": "7A5C12"}
green, amber, red = (PatternFill("solid", start_color=c) for c in ("C6EFCE", "FFEB9C", "FFC7CE"))


def header(ws, cols, height=58, kinds=None):
    for ci, (h, w) in enumerate(cols, start=1):
        c = ws.cell(row=1, column=ci, value=h)
        c.fill = PatternFill("solid", start_color=(kinds or {}).get(h, "1F3864"))
        c.font = Font(name=FONT, bold=True, color="FFFFFF")
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        c.border = BORDER
        ws.column_dimensions[L(ci)].width = w
    ws.row_dimensions[1].height = height


wb = Workbook()

# ---- Scoring tab: points per rating, referenced by the Fit score formulas ----
sc = wb.active
sc.title = "Scoring"
sc["A1"] = "Points for each rating (edit the blue cells; the Jobs tab recalculates)"
sc["A1"].font = Font(name=FONT, bold=True, size=12)
for ci, h in enumerate(["Rating", "Yes", "Partial", "No"], start=1):
    sc.cell(row=3, column=ci, value=h).font = Font(name=FONT, bold=True)
W = {}
for i, r in enumerate(RATINGS, start=4):
    sc.cell(row=i, column=1, value=r["label"]).font = Font(name=FONT)
    for ci, v in ((2, Y), (3, P), (4, N)):
        c = sc.cell(row=i, column=ci, value=r["pts"][v])
        c.font, c.fill = Font(name=FONT, color="0000FF"), PatternFill("solid", start_color="FFFF00")
    W[r["key"]] = i
near_row = len(RATINGS) + 5
sc.cell(row=near_row, column=1, value=f"Office within this many km of {cfg['home']['label']}").font = Font(name=FONT)
sc.cell(row=near_row, column=2, value=cfg["home"]["near_km"])
sc.cell(row=near_row + 1, column=1, value="... adds this many points (remote roles get none)").font = Font(name=FONT)
sc.cell(row=near_row + 1, column=2, value=cfg.get("near_bonus", 0))
for row in (near_row, near_row + 1):
    sc.cell(row=row, column=2).font = Font(name=FONT, color="0000FF")
    sc.cell(row=row, column=2).fill = PatternFill("solid", start_color="FFFF00")
sc.cell(row=near_row + 3, column=1, value="Ratings are the AI agent's reading of each job ad. Change any Yes / Partial / No "
        "on the Jobs tab and the score updates. Pay marked 'est.' is an estimate.").font = Font(name=FONT)
sc.column_dimensions["A"].width = 70

# ---- Jobs tab ----
ws = wb.create_sheet("Jobs", 0)
header(ws, COLS, kinds={r["label"]: FILLS[r["kind"]] for r in RATINGS})
last = len(jobs) + 1
km_col = L(C["km from home"])
wrap = {C[h] for h in ("Role", "Location", "Office", "Pay (listed or est.)", "Contract", f"{skill} years asked",
                       "Software years asked", "What the job is", "Why it fits / caveats", "Source")}
centre = {C[h] for h in ("Rank", "Fit score", "Status", "km from home", "Posted", "Applicants", "Years a hard minimum?")}
centre |= set(range(R0, R0 + len(RATINGS)))
for i, j in enumerate(jobs):
    r = i + 2
    vals = [None, None, j.get("status", ""), j["company"], j["role"], j.get("location", ""), j.get("office", ""),
            j.get("km"), j.get("salary", ""), j.get("contract", ""), j.get("posted", ""), j.get("applicants", ""),
            j.get("main_years") or "Not stated", j.get("software_years") or "Not stated", j.get("hard_minimum", ""),
            j.get("summary", ""), j.get("why", ""), *[rating(j, rt) for rt in RATINGS], j["link"], j.get("source", "")]
    for ci, v in enumerate(vals, start=1):
        c = ws.cell(row=r, column=ci, value=v)
        c.font, c.border = Font(name=FONT, size=10), BORDER
        c.alignment = Alignment(wrap_text=ci in wrap, vertical="top", horizontal="center" if ci in centre else "left")
    terms = []
    for k, rt in enumerate(RATINGS):
        cell, w = f"{L(R0 + k)}{r}", W[rt["key"]]
        terms.append(f'IF({cell}="Yes",Scoring!$B${w},IF({cell}="Partial",Scoring!$C${w},Scoring!$D${w}))')
    terms.append(f"IF(AND(ISNUMBER({km_col}{r}),{km_col}{r}<=Scoring!$B${near_row}),Scoring!$B${near_row + 1},0)")
    fs = ws.cell(row=r, column=C["Fit score"], value="=" + "+".join(terms))
    fs.number_format, fs.font = "0.00", Font(name=FONT, size=10, bold=True)
    ws.cell(row=r, column=C["km from home"]).number_format = "0.0"
    ws.cell(row=r, column=C["Rank"], value=f"=RANK({L(C['Fit score'])}{r},${L(C['Fit score'])}$2:${L(C['Fit score'])}${last})")
    link = ws.cell(row=r, column=C["Link"])
    link.hyperlink = j["link"]
    link.font = Font(name=FONT, size=10, color="0563C1", underline="single")
    ws.row_dimensions[r].height = 100
    if str(j.get("posted", ""))[:10] == day:  # posted today: shade the row so it stands out
        for ci in range(1, len(vals) + 1):
            ws.cell(row=r, column=ci).fill = PatternFill("solid", start_color="F8CBAD")

if jobs:
    first, end = L(R0), L(R0 + len(RATINGS) - 1)
    dv = DataValidation(type="list", formula1='"Yes,Partial,No"', allow_blank=False)
    ws.add_data_validation(dv)
    dv.add(f"{first}2:{end}{last}")
    for k, rt in enumerate(RATINGS):
        col = L(R0 + k)
        good = rt["kind"] != "avoid"
        ws.conditional_formatting.add(f"{col}2:{col}{last}", CellIsRule(operator="equal", formula=['"Yes"'], fill=green if good else red))
        ws.conditional_formatting.add(f"{col}2:{col}{last}", CellIsRule(operator="equal", formula=['"Partial"'], fill=amber))
        if rt["kind"] == "must":
            ws.conditional_formatting.add(f"{col}2:{col}{last}", CellIsRule(operator="equal", formula=['"No"'], fill=red))
    fsc = L(C["Fit score"])
    ws.conditional_formatting.add(f"{fsc}2:{fsc}{last}", ColorScaleRule(
        start_type="min", start_color="F8696B", mid_type="percentile", mid_value=50, mid_color="FFEB84",
        end_type="max", end_color="63BE7B"))
ws.freeze_panes = f"{L(C['Role'])}2"
ws.auto_filter.ref = f"A1:{L(len(COLS))}{last}"

# ---- Closed and notes tabs ----
if data.get("closed"):
    cl = wb.create_sheet("Closed since last time", 1)
    header(cl, [("Company", 26), ("Role", 46), ("Why", 50), ("Link", 50)], height=30)
    for ri, c_ in enumerate(data["closed"], start=2):
        for ci, v in enumerate([c_["company"], c_["role"], c_["why"], c_["link"]], start=1):
            cell = cl.cell(row=ri, column=ci, value=v)
            cell.font, cell.border = Font(name=FONT, size=10), BORDER
            cell.alignment = Alignment(wrap_text=True, vertical="top")
ns = wb.create_sheet("Notes")
for i, line in enumerate(data.get("notes", []), start=1):
    ns.cell(row=i, column=1, value=line).font = Font(name=FONT, bold=bool(line) and not line.startswith("-") and len(line) < 60)
ns.column_dimensions["A"].width = 150

wb.calculation.fullCalcOnLoad = True
out = ROOT / f"Jobs_{day}.xlsx"
wb.save(out)
print(f"saved {out.name}: {len(jobs)} roles, {len(data.get('closed', []))} closed")
for j in jobs:
    print(f"{score(j):6.2f}  [{j.get('status', '')}] {j['company']} | {j['role']}")
