---
name: job-search-setup
description: Set up a personal, repeatable job search with Claude Code or Codex - interview the user about the roles they want, install the Bright Data plugin and CLI and check the tools, create a job-search project with scripts, config and a daily refresh skill, and do the first run. Use when the user asks to set up the job search, "the job search process", a job-hunt workflow like a friend's, or to start the job-search kit.
---

# Set up the job search

This skill creates a job-search project for the user. Afterwards they open that folder in their coding agent
(Claude Code or Codex) and say "run the job search" each day; its own `refresh-job-list` skill does the rest and
produces a ranked spreadsheet of open roles they haven't applied to yet.

This skill works in Claude Code and in Codex. Where a step differs, it says so. "The question tool" means a
multiple-choice prompt if your agent has one (Claude Code's AskUserQuestion); without one, ask the same question as
a short numbered list and let the user reply with numbers.

How it works, in one paragraph you can tell the user: scripts search LinkedIn (through Bright Data, a paid scraping
service) and companies' public job boards; they drop roles already seen or applied to; the AI agent reads each
remaining ad against the user's criteria, rates it and writes a two-line verdict; a script scores the ratings and
builds a dated .xlsx. Everything personal lives in `config.json` and `notes/criteria.md` in the project.

The project template is in this skill's folder: `template/` (next to this file).

Work through the steps in order. Keep the user informed in plain language; they may not be technical.

## 1. Bright Data first, then a quick tool check

**In Claude Code, install the Bright Data plugin first.** It comes from Anthropic's official plugin marketplace.
Ask the user, then run:
```bash
claude plugin install brightdata-plugin@claude-plugins-official
```
If the user prefers, they can add it themselves from the app's plugin menu or with `/plugin` in the terminal.
Then install the Bright Data CLI (`bdata`) and log in, following the plugin's `agent-onboarding` skill. Plugin skills
may only load in a new session, so if it isn't available yet, carry on without restarting, as below.

**In Codex (or any other agent), skip the plugin**: it's Claude Code only, and the workflow doesn't need it. Install
the CLI and log in directly:
- Install: `npm install -g @brightdata/cli`. On Mac or Linux, `curl -fsSL https://cli.brightdata.com/install.sh | bash`
  also works.
- Log in: the user runs `bdata login` themselves. It opens a browser where they sign up or sign in. Never ask for,
  type or store their API key or password.

Either way, the scripts call the `bdata` CLI directly, so the CLI must be installed and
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
- copy `.claude/skills/refresh-job-list/` to `.agents/skills/refresh-job-list/` as well. Claude Code reads project
  skills from `.claude/skills`, Codex from `.agents/skills`; with both, the project works in either agent.

The `.gitignore` keeps their personal files (`config.json`, `notes/criteria.md`, `data/`, the spreadsheets) out of
git. If they ever put the project on GitHub, only the scripts and examples go up. Leave it in place.

## 3. Interview the user

The interview settles two things: **what jobs to search for**, and **within those jobs, what must be there, what
would be nice, and what to avoid**. Everything else gets a default the user can change in the summary at step 4.

Ask **one question per message**. Start it with one plain line on why you're asking, then wait for the answer before
asking the next. Keep each question short; offer examples, not sub-questions. If an answer already covers a later
question, skip that question.

0. *Shortcut, ask first.* "Do you have a CV or LinkedIn profile you can point me to?"
   Why: I can draft your answers from it, so for each question below you only correct my guess.
   If they share one, ask each later question as "Here's what I'd put: ... Anything to change?"
1. "What kind of job are you looking for?" (e.g. "backend engineer", "product designer")
   Why: this becomes the job titles and keywords searched every day.
2. Seniority, with the question tool. First, single choice: "Do you want to target particular levels, avoid
   particular levels, both, or no preference?" Then, for each of target / avoid they chose, a multi-select of the
   levels: Junior / graduate; Mid-level; Senior; Lead / staff / principal and above.
   Why: targeted levels rank higher on the list; avoided levels are left off it entirely.
3. Where they'll work, with the question tool, single choice: "Do you want office or hybrid roles, fully remote
   roles, or either?"
   Why: this decides whether the daily searches look for jobs in your city, remote jobs open to your country, or
   both.
   Then, whatever they chose: "Which city or area would you like to work in, and roughly where do you live (an area or
   postcode)?" For fully remote, the city is the one they'd pick if a good role needed some office days.
   Why: even remote jobs usually only hire people in certain countries, so I need to know where you are; the city is
   searched too.
   Then, unless they chose fully remote only: "How far would you happily commute? Offices within that many km of
   home get a bonus." (e.g. 5 km for cycling, 15 km for a train or bus line)
Questions 4-6 are about the job posts themselves: you'll read every post and rate it against these answers.
Introduce them once: "Next, three questions about what you look for when you read a job post."

4. **Must-haves.** "What must a job post have for you to apply? Usually 2-3 things." (e.g. a main skill,
   fully remote, a product company)
   Why: posts that have all of these go to the top; a post missing one drops far down the list.
5. **Nice-to-haves.** "What in a job post would be a plus, but you'd still apply without it?" (e.g. pay around a
   figure, a domain you care about, a small team, a company you'd love to work for)
   Why: these decide the order among posts that already have your must-haves. Companies you name also get their own
   job boards checked every run.
6. **Things to avoid.** "What in a job post would put you off?" (e.g. heavy on-call, a bank, contract work, a
   particular company)
   Why: these push a post down the list.
   Then, with the question tool, a multi-select of the things they named: "Should any of these leave a post off the
   list entirely, rather than just ranking it lower?" Ticked items are left out; the rest rank lower.
7. "Have you already applied for any jobs? If so, where's the record: a folder, a spreadsheet, or just memory?"
   Why: every run leaves out roles you've applied for, so the list shows only ones still worth applying to. This
   record is the only way I know what you've applied for, and it's used for nothing else.
   If they already keep a folder per application, use it as `applications_folder`. Otherwise create
   `applications/` in the project (the `.gitignore` already keeps it out of git); explain at hand-over how to use it.

Defaults (shown in the step 4 summary, not asked): contract roles are included; roles posted remote across a wider
region (e.g. "remote Europe") count against, unless they want fully remote roles only; company boards to watch are the ones they named plus a few strong
employers in their field and city; no pay band unless they gave one.

## 4. Write their config

Fill in `config.json` from the answers (the example file shows every field):
- `criteria`: one entry per must / nice / avoid item, short labels starting `MUST:`, `NICE:` or `AVOID:`, a short
  `key`. Use `"default": "Y"` for a must-have the searches already guarantee (e.g. location). Use
  `"drop_if_yes": true` for each item they ticked in question 6 (left out entirely). Adjust `points` only if they
  ask.
- `screen.required`: one regex per hard must-have that a job description must mention (e.g. the main skill and its
  frameworks). Keep these loose; you'll read the ads properly later.
- `screen.exclude_companies`, `screen.exclude_titles`: a company or job title they ticked in question 6, plus title words for each
  avoided level (e.g. `junior|graduate|intern`, `\bstaff\b|\bprincipal\b|director|head of`). Drop the example's
  level words for any level they didn't avoid.
- Targeted levels: `senior_title` is a regex for their title words, and `auto_criteria.senior.label` names them
  (e.g. "BONUS: Senior or lead"). With no targeted level, set `senior_title` to `""` (no bonus). Set the searches'
  `experience_level` to `"Mid-Senior level"` only when every level they'd take is senior or above.
- `pay_band_k`: the band they gave. If they gave none, use `[0, 0]` so pay doesn't change any score.
- `home` lat/lon: look up the area they gave; `home.near_km`: their commute radius (keep the example's value if
  they didn't give one). `local_location` / `not_local_location`: regexes for "based here" and
  "posted region-wide". `board_location_keep`: their city and country; `board_remote_regions`: the regions a remote
  role must name for them to be able to take it (a bare "remote" on a company board is usually US-only).
- `linkedin.searches`: 10-20 searches mixing role titles and skill keywords. Give each a short unique `name`. Mark
  searches in another city with `"check_eligibility": true` (only kept if the ad says people where they live can
  apply). How they split depends on question 3:
  - Office or hybrid: mostly their city, plus a few remote ones for their country (`"remote": "Remote"`, location
    the country).
  - Fully remote: mostly remote ones for their country, plus a few for their city to catch remote roles that are
    only listed there. Add a must-have "Fully remote" if they didn't name one in question 4. Set `near_bonus` to 0 (no commute) and
    `auto_criteria.not_local.yes` to 0, since roles posted remote across a wider region are what they're after.
  - Either: roughly half city, half remote, and the usual defaults.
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

Show them a short summary of the config (searches, must-haves, nice-to-haves, what counts against, what's left
out, the defaults from step 3, how many past applications were recorded), then ask one question: "Anything to
change?" Adjust before going on.

## 5. First run

Open the project's `.claude/skills/refresh-job-list/SKILL.md` and follow it for today's date, from the project
folder. On the first run there is no earlier list, so every role is new: read them all (or, if there are many, the
strongest 25-40 first and say so). Start with a smaller `limit_per_search` (e.g. 20) if they're worried about cost.

## 6. Review the scoring

After the first run, summarise in chat how roles are scored, in plain words and with their own criteria and the point
values from their `config.json`, not the defaults below. They don't need the spreadsheet open for this, though they
can open it to see the resulting ranking. A short table, for example:

| What gets checked in each post | Has it | Partly | Doesn't |
|---|---|---|---|
| Must-haves (list each) | +2 | -0.5 | -3 |
| Nice-to-haves (list each) | +0.5 | +0.25 | 0 |
| Things to avoid (list each) | -1.5 | -0.75 | 0 |
| A level you targeted (name them) | +1 | | |
| Pay in your band (if they gave one) | +1 | | |
| Posted remote across a wider region | -2 | | |
| Office within N km of home | +2 | | |

Then list what is left off the list entirely (avoided levels, companies, ticked items from question 6) and what is
never a filter, only a score (everything else, must-haves included).

Ask one question: "Anything you'd like to weigh more or less, add, or remove?" Examples help: "make the commute
bonus bigger", "on-call should count against more", "widen the radius to 10 km". Make the change in
`config.json` (and `notes/criteria.md` if it's a new preference), then rebuild today's sheet without searching
again: `python scripts/compose.py <day>` and `python scripts/build_xlsx.py <day>` (ask them to close the
spreadsheet first). Repeat until they're happy.

## 7. Hand over

Tell them:
- Open the project folder in Claude Code or Codex and say "run the job search" each day (or a few times a week).
- Applying to a role: make a sub-folder for it in the applications folder named `YYYY_MM_DD_company_role`, with the
  ad saved inside as a PDF (or just say "I applied to X"). A `_x` suffix for a dead role is optional; it still
  counts as applied. The next run records it and leaves it off the spreadsheet. That record is the only way the
  agent knows what they've applied for, so keeping it up to date keeps the list to roles still worth applying to.
- Changing what they want: just say it ("count frontend roles against me more", "leave out banks"); the agent updates
  `notes/criteria.md` and `config.json`.
- Where things are: `Jobs_<date>.xlsx` in the project; the Scoring tab holds the weights, and the scoring can be
  changed any time the same way as in step 6.
