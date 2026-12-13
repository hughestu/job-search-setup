# Job search kit for Claude Code

A Claude Code skill that sets up a daily job search for you. Each run gives you a ranked spreadsheet of open roles
that fit what you want and that you haven't applied to yet.

## What you need

- **Claude Code** (desktop app, terminal or VS Code).
- **A Bright Data account** with some credit. It's used to search LinkedIn jobs; you pay per result. A daily run is
  usually a few hundred results. Check current prices in your Bright Data dashboard.
- Nothing else to install up front. The setup skill installs the Bright Data plugin and command-line tool first,
  then checks that Python and the other tools are there, and only asks you to install anything that's missing.

## Install

1. Put this repository in your personal skills folder:
   ```
   git clone https://github.com/hughestu/job-search-setup ~/.claude/skills/job-search-setup
   ```
   On Windows, `~` is `C:\Users\<you>`. No git? Download the ZIP from GitHub and extract it there instead.
   Check that `SKILL.md` ends up directly inside that folder, i.e. `...\skills\job-search-setup\SKILL.md`:
   extracting a ZIP often adds an extra folder level (`job-search-setup\job-search-setup\` or
   `job-search-setup-main\`). If you see that, move the files up one level, otherwise Claude won't find the skill.
2. Start Claude Code (in any folder) and say: **"set up my job search"**.

Have your list of jobs you've already applied for to hand (a folder, a spreadsheet, or just from memory). Claude
records them so they're left off every spreadsheet, and the list shows only roles you haven't applied for yet.

Claude checks your tools, asks what kind of job you want, creates a `job-search` project folder, and does the first
run with you. Allow about an hour the first time, most of it the Bright Data sign-up and the first run.

## Every day after that

Open the `job-search` folder in Claude Code and say **"run the job search"**. A new `Jobs_<date>.xlsx` appears in
the folder 15-30 minutes later.

- When you apply for a role, make a folder for it in your applications folder (Claude tells you the format). The next
  run leaves it off the list.
- When you notice something you do or don't want, just tell Claude ("leave out banks", "frontend roles should count
  against more"). It updates your criteria, and every later run uses them.

## Rules the kit keeps

- The kit never scrapes job sites itself. LinkedIn listings come from Bright Data's LinkedIn job listings dataset (a
  commercial data provider, under your own account and its terms), and company job boards from their public APIs
  (Ashby, Greenhouse, Workable, Lever). Indeed is never used: its terms forbid scraping.
- Your Bright Data login stays in the Bright Data CLI. Claude never sees or stores your key.
- Your personal files (settings, criteria, applications, spreadsheets) stay in your project folder, and its
  `.gitignore` keeps them out of git.

## Status

Built from one person's daily job search and tested end to end on Windows. Mac and Linux should work but haven't
been tried yet. Issues and pull requests are welcome.

## Licence

MIT. See [LICENSE](LICENSE).
