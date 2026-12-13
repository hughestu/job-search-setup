# Job search kit for Claude Code and Codex

An agent skill that sets up a daily job search for you. Each run gives you a ranked spreadsheet of open roles
that fit what you want and that you haven't applied to yet. It works in Claude Code and in OpenAI's Codex.

## What you need

- **Claude Code** (desktop app, terminal or VS Code) or **Codex** (CLI, app or IDE extension). Not the ChatGPT
  chat app: the kit runs scripts and command-line tools on your own computer.
- **A Bright Data account** with some credit. It's used to search LinkedIn jobs; you pay per result. A daily run is
  usually a few hundred results. Check current prices in your Bright Data dashboard.
- Nothing else to install up front. The setup skill installs the Bright Data command-line tool (in Claude Code, the
  Bright Data plugin first), then checks that Python and the other tools are there, and only asks you to install
  anything that's missing.

## Install

1. Put this repository in your personal skills folder:

   | Agent | Command |
   |---|---|
   | Claude Code | `git clone https://github.com/hughestu/job-search-setup ~/.claude/skills/job-search-setup` |
   | Codex | `git clone https://github.com/hughestu/job-search-setup ~/.agents/skills/job-search-setup` |

   On Windows, `~` is `C:\Users\<you>`. No git? Download the ZIP from GitHub and extract it there instead.
   Check that `SKILL.md` ends up directly inside that folder, i.e. `...\skills\job-search-setup\SKILL.md`:
   extracting a ZIP often adds an extra folder level (`job-search-setup\job-search-setup\` or
   `job-search-setup-main\`). If you see that, move the files up one level, otherwise the agent won't find the skill.
   Codex: if the skill doesn't show up, restart Codex. Older Codex versions read personal skills from
   `~/.codex/skills` instead.
2. Start your agent (in any folder) and say: **"set up my job search"**. In Codex you can also type
   `$job-search-setup`.

Have your list of jobs you've already applied for to hand (a folder, a spreadsheet, or just from memory). The agent
records them so they're left off every spreadsheet, and the list shows only roles you haven't applied for yet.

The agent checks your tools, asks what kind of job you want, creates a `job-search` project folder, and does the
first run with you. Allow about an hour the first time, most of it the Bright Data sign-up and the first run.

## Every day after that

Open the `job-search` folder in Claude Code or Codex and say **"run the job search"**. A new `Jobs_<date>.xlsx`
appears in the folder 15-30 minutes later. The project carries its daily skill for both agents (`.claude/skills`
and `.agents/skills`), so you can switch between them.

- When you apply for a role, make a folder for it in your applications folder (the agent tells you the format). The
  next run leaves it off the list.
- When you notice something you do or don't want, just say so ("leave out banks", "frontend roles should count
  against more"). The agent updates your criteria, and every later run uses them.

## Rules the kit keeps

- The kit never scrapes job sites itself. LinkedIn listings come from Bright Data's LinkedIn job listings dataset (a
  commercial data provider, under your own account and its terms), and company job boards from their public APIs
  (Ashby, Greenhouse, Workable, Lever). Indeed is never used: its terms forbid scraping.
- Your Bright Data login stays in the Bright Data CLI. The agent never sees or stores your key.
- Your personal files (settings, criteria, applications, spreadsheets) stay in your project folder, and its
  `.gitignore` keeps them out of git.

## Status

Built from one person's daily job search and tested end to end with Claude Code on Windows. Codex support follows
OpenAI's skills documentation but hasn't been tried yet, nor have Mac and Linux. Issues and pull requests are
welcome.

## Licence

MIT. See [LICENSE](LICENSE).
