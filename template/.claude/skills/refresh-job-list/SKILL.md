---
name: refresh-job-list
description: Run the job search - read the applications folder, search LinkedIn (Bright Data) and company job boards, read and rate the new roles, and build a new ranked Jobs_<date>.xlsx. Use when the user asks to run, rerun or refresh the job search, find new roles, or build today's job sheet.
---

# Refresh the job list

Each run produces `Jobs_<today>.xlsx` in the project root: every open role that fits, that the user hasn't applied
to, from any date, with new roles marked and today's postings shaded. Work from the project root. `<day>` is today
(YYYY-MM-DD). Use `python` (or `python3`) with `PYTHONIOENCODING=utf-8` set on Windows.

## What decides fit

Read `notes/criteria.md` (the user's own words) and `config.json` (`criteria`, `screen`, locations) before rating
anything. The rating keys in `config.json` `criteria` are the columns you fill in. When the user tells you a new
preference ("I don't want X", "Y should count more"), add it to `notes/criteria.md` and, if it needs a column or a
filter, to `config.json`, so every later run applies it. Say what you changed.

## Rules

- **Never use Indeed** in any form (its terms forbid scraping). If the user wants an Indeed ad read, they can save it
  as a PDF.
- LinkedIn only through Bright Data's LinkedIn job listings dataset (`scripts/run_searches.py` uses it via the
  `bdata` CLI). Company boards through their public APIs (`scripts/fetch_boards.py`).
- Never filter LinkedIn searches on job type: Bright Data silently drops every role that doesn't match, which once
  hid every contract role.
- Each run writes a new dated file; never overwrite an earlier spreadsheet.

## Steps

1. **Applications.** `data/applied.json` exists so that roles the user has applied for are left off every new
   spreadsheet, and the list shows only roles they haven't applied for yet. List the folder in `config.json`
   `applications_folder` (one sub-folder per application, `YYYY_MM_DD_company_role`; a `_x` suffix means rejected or
   dead, but the role still counts as applied). Compare **every** folder, not just recent ones, with
   `data/applied.json`. Also add any application the user has mentioned in chat ("I applied to X"). For any missing, read the first page of the saved ad for the exact company and title, and add
   `{"date", "company", "role", "match": ["Company|title fragment"]}`. A match is a list of `|`-separated fragments
   that must all appear in "company | role" (case-insensitive). Never match on an agency name alone: that hides every
   later role from the agency.
2. **Company boards**, then the diff (prints new board postings and writes the LinkedIn re-check list):
   ```bash
   python scripts/fetch_boards.py <day>
   python scripts/diff_boards.py <day>
   ```
   Read the description of any new board posting that might fit (in `data/<day>/boards.json`).
3. **LinkedIn**: `python scripts/run_searches.py <day>` takes 5-15 minutes. Tell the user it's running. If your
   agent can run commands in the background and tell you when they end, do that and don't poll; otherwise run it in
   the foreground with a timeout of at least 20 minutes.
4. **Screen**:
   ```bash
   python scripts/screen.py <day>
   python scripts/screen.py <day> show <id> <id> ...
   ```
   Read every role in the first list with `show`. Skim the second list (roles missing a required keyword) for
   AI-titled or strong-brand roles and read those too: some good ads never name the obvious keyword.
   For searches marked `check_eligibility`, only keep a role if the ad says people where the user lives can apply.
   Watch for re-advertised roles the user already applied to (same job, new ID, slightly new title), and for
   several agencies advertising one client's role (say "apply through one agency only").
   The re-check section lists roles on the list that have CLOSED.
5. **Write `data/<day>/day.json`** (format in the docstring of `scripts/compose.py`):
   - `closed`: roles now gone (LinkedIn id or board link -> reason).
   - `updates`: roles reposted (new `link`, `posted`, `"status": "Reposted"`) or with new information.
   - `new`: one entry per new role: `summary` (what the job is, plain English, 1-2 sentences), `why` (why it fits,
     then "Caveats: ..."), `r` with a Y / P / N for each criterion key in `config.json`, `pay_est` [lo, hi] in
     thousands when no salary is listed, `office` [text, km] or [text, lat, lon] for an office-based role (look the
     office up), `"senior": true` when the ad puts the role at a level the user targets (`auto_criteria.senior` label in
     `config.json`) without saying so in the title.
   - `notes`: what was searched, the counts from screen.py, and what was left out and why.
   Then fill in `data/role_terms.json` for every role without an entry: run `python scripts/role_terms.py <day>`,
   read the printed sentences, and record contract status and the years asked for (rules in that script's docstring).
6. **Build**:
   ```bash
   python scripts/compose.py <day>
   python scripts/build_xlsx.py <day>
   ```
   Check the printed ranking makes sense; if a role you expected was dropped as "applied", check the match pattern.
7. **Report** to the user: link the spreadsheet, then a short table of the new roles worth a look with the caveat
   that matters for each, roles that closed, and notable roles left out. Keep it short and plain.

## Scoring

Points per rating live in `config.json` (`points`, `auto_criteria`, `near_bonus`) and on the spreadsheet's Scoring
tab. A criterion with `"drop_if_yes": true` removes the role from the list when rated Yes.
