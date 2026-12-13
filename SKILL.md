---
name: job-search-setup
description: Set up a personal, repeatable job search with Claude Code - interview the user about the roles they want, install the Bright Data plugin and CLI and check the tools, create a job-search project with scripts, config and a daily refresh skill, and do the first run. Use when the user asks to set up the job search, "the job search process", a job-hunt workflow like a friend's, or to start the job-search kit.
---

# Set up the job search

This skill creates a job-search project for the user. Afterwards they open that folder in Claude Code and say
"run the job search" each day; its own `refresh-job-list` skill does the rest and produces a ranked spreadsheet of
open roles they haven't applied to yet.

How it works, in one paragraph you can tell the user: scripts search LinkedIn (through Bright Data, a paid scraping
service) and companies' public job boards; they drop roles already seen or applied to; Claude reads each remaining
ad against the user's criteria, rates it and writes a two-line verdict; a script scores the ratings and builds a
dated .xlsx. Everything personal lives in `config.json` and `notes/criteria.md` in the project.

The project template is in this skill's folder: `template/` (next to this file).

Work through the steps in order. Keep the user informed in plain language; they may not be technical.

## 1. Bright Data first, then a quick tool check

**Install the Bright Data plugin first.** It comes from Anthropic's official plugin marketplace. Ask the user, then run:
```bash
claude plugin install brightdata-plugin@claude-plugins-official
```
If the user prefers, they can add it themselves from the app's plugin menu or with `/plugin` in the terminal.
Then install the Bright Data CLI (`bdata`) and log in, following the plugin's `agent-onboarding` skill. Plugin skills
may only load in a new session, so if it isn't available yet, carry on without restarting:
- Install: `npm install -g @brightdata/cli`. On Mac or Linux, `curl -fsSL https://cli.brightdata.com/install.sh | bash`
  also works.
- Log in: the user runs `bdata login` themselves. It opens a browser where they sign up or sign in. Never ask for,
  type or store their API key or password.

The plugin is the starting point, but the scripts call the `bdata` CLI directly, so the CLI must be installed and
logged in. The Bright Data connector (MCP) alone isn't enough.

**Then run one check.** Most machines already have the tools, so don't walk the user through installs unless
something fails:
```bash
python --version && python -c "import openpyxl" && bdata version && bdata budget
```
(use `python3` if `python` isn't found). Fix only what fails, and say what you'll install before you install it:
- openpyxl missing: `python -m pip install openpyxl`.
- Python missing: point them to python.org (on Windows, tick "Add to PATH").
- `bdata` missing because Node.js isn't installed (the CLI needs Node 20 or later): point them to nodejs.org, then
  `npm install -g @brightdata/cli`.
- `bdata budget` fails: they're not logged in (`bdata login`), or the account has no credit.

The user needs a Bright Data account with some credit. The LinkedIn job listings dataset is billed per record
returned, and a daily run returns roughly 200-1,000 records. Tell them to check current pricing in their Bright Data
dashboard and to keep `limit_per_search` modest at first.

On Windows, set `PYTHONIOENCODING=utf-8` when running the scripts.

## 2. Create the project

Ask where to create it (default: a new folder `job-search` in their home or documents folder). Copy everything in
`template/` there, including the hidden `.claude` folder and `.gitignore`, then:
- `config.example.json` -> `config.json`
- `notes/criteria.example.md` -> `notes/criteria.md`
- create `data/applied.json` as `{"applied": []}` and `data/role_terms.json` as `{}`

The `.gitignore` keeps their personal files (`config.json`, `notes/criteria.md`, `data/`, the spreadsheets) out of
git. If they ever put the project on GitHub, only the scripts and examples go up. Leave it in place.

## 3. Interview the user

Ask conversationally, a few questions at a time (use the question tool for choices). Cover:
1. The role(s) they want, their experience (years, strongest skills, anything distinctive), seniority.
2. Where: city, country, commute (a home area or postcode for distances), remote preferences. Whether roles posted
   remote-across-a-region (e.g. "remote Europe") should count against a role.
3. Must-haves (the 2-3 things a role can't lack), nice-to-haves, things that count against, and things to leave
   out entirely (companies, industries, job types, levels).
4. Pay: the band they're targeting and the currency.
5. Contract roles: include them? (Default yes; the sheet has a Contract column.)
6. Companies they'd love to work for (their job boards get checked every run).
7. **Jobs they've already applied for.** Flag this clearly, because most people have applied somewhere before they
   start. Explain why it matters: it's how Claude knows which roles to leave out. Every run drops roles they've
   applied for, so each new spreadsheet lists only roles they haven't applied for yet. The workflow uses this
   record for nothing else. Ask:
   - Have they already applied for any jobs, and where is the record: a folder, a spreadsheet, a list in an email,
     or just memory? Any of these will do.
   - Where to keep the record from now on. Suggest an applications folder with one sub-folder per application named
     `YYYY_MM_DD_company_role`, with the ad saved inside as a PDF. Adding a `_x` suffix when a role is dead is
     optional; the role still counts as applied. Ask for the path, and create the folder if they agree. Making the
     sub-folder when they apply is all they need to do; Claude picks it up on the next run.
   Past applications don't need to be moved into this folder. Step 4 records them as they are.

## 4. Write their config

Fill in `config.json` from the answers (the example file shows every field):
- `criteria`: one entry per must / nice / avoid item, short labels starting `MUST:`, `NICE:` or `AVOID:`, a short
  `key`. Use `"default": "Y"` for a must-have the searches already guarantee (e.g. location). Use
  `"drop_if_yes": true` for anything they want left out entirely. Adjust `points` only if they ask.
- `screen.required`: one regex per hard must-have that a job description must mention (e.g. the main skill and its
  frameworks). Keep these loose; Claude reads the ads properly later.
- `screen.exclude_companies`, `screen.exclude_titles`: from their "leave out" answers.
- `home` lat/lon: look up the area they gave. `local_location` / `not_local_location`: regexes for "based here" and
  "posted region-wide". `board_location_keep`: their city and country; `board_remote_regions`: the regions a remote
  role must name for them to be able to take it (a bare "remote" on a company board is usually US-only).
- `linkedin.searches`: 10-20 searches mixing role titles and skill keywords for their city, plus a few remote ones
  for their country (`"remote": "Remote"`). Give each a short unique `name`. Set `experience_level` to
  `"Mid-Senior level"` if they want senior roles, else leave it out. Mark searches in another city with
  `"check_eligibility": true` (only kept if the ad says people where they live can apply).
- `boards`: find each company's board with `python scripts/fetch_boards.py probe <slug> ...` (try the company
  name in lowercase, with and without hyphens). Keep only slugs that are found.
Write `notes/criteria.md` in their own words from the interview.
Then run `python scripts/make_searches.py`.

Record the applications they already have in `data/applied.json`, one entry each:
`{"date": "YYYY-MM-DD", "company": "...", "role": "...", "match": ["Company|title fragment"]}`. Read them from
whatever they gave you: their applications folder (for each sub-folder, read the saved ad, e.g. the first page of a
PDF, to get the exact company and title), a spreadsheet, or a list they type or paste. A `match` entry is a list of
`|`-separated fragments that must all appear in "company | role" (case-insensitive). Use the company plus a
distinctive part of the title. Never match on an agency name alone, because that hides every later role from that
agency. If the date isn't known, use today's. Read the list back to them and ask whether anything is missing.

Show them a short summary of the config (searches, must-haves, what's left out, how many past applications were
recorded) and adjust before going on.

## 5. First run

Open the project's `.claude/skills/refresh-job-list/SKILL.md` and follow it for today's date, from the project
folder. On the first run there is no earlier list, so every role is new: read them all (or, if there are many, the
strongest 25-40 first and say so). Start with a smaller `limit_per_search` (e.g. 20) if they're worried about cost.

## 6. Hand over

Tell them:
- Open the project folder in Claude Code and say "run the job search" each day (or a few times a week).
- Applying to a role: make its folder in the applications folder (or tell Claude "I applied to X"). The next run
  records it and leaves it off the spreadsheet. That record is the only way Claude knows what they've applied for,
  so keeping it up to date keeps the list to roles that are still worth applying to.
- Changing what they want: just say it ("count frontend roles against me more", "leave out banks"); Claude updates
  `notes/criteria.md` and `config.json`.
- Where things are: `Jobs_<date>.xlsx` in the project; the Scoring tab holds the weights.
