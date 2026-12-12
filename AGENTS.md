# AGENTS.md

Instructions for an AI agent working in a church's repository. Read this first, every
session. Then read the guide for the tool you are about to use.

## What this repository is

One church's sermons, and the tools that work on them. No server and no database.

| Path | What it is | May you change it? |
| --- | --- | --- |
| `church.toml` | Every setting for this church. | Yes, when the church asks. |
| `data/` | The sermons: details, transcripts and summaries, one JSON file each. | Yes, in the format in `docs/data-format.md`. |
| `branding/` | The church's logo, icons, stylesheet and page templates. | Yes, when the church asks. |
| `docs/` | The guides, and `data-format.md`, the format every tool reads and writes. | No. |
| `tools/` | The tools. Each has its own `AGENTS.md` and guides. | No. See "Leave the tools alone". |
| `.github/workflows/` | What GitHub runs. | Only the schedule times. |
| `CHANGELOG.md` | What changed in each version of the tools. | No. |

## The tools

| Tool | What it does | Start with |
| --- | --- | --- |
| `tools/sermon-index/` | Gathers sermons from a podcast feed or YouTube playlist, transcribes and summarizes them, and builds the searchable website. | `tools/sermon-index/AGENTS.md` |

## Who does the weekly work

Read `[weekly] run_by` in `church.toml` before doing anything:

- `"actions"`: GitHub gathers, transcribes and summarizes new sermons on a schedule. Do not
  do that work yourself unless a person asks; you would be doing it twice.
- `"agent"`: you do it. Follow "An agent does it" in `docs/weekly.md`.

## Rules that must not be broken

- **No ESV text, anywhere.** Do not store, display, fetch or process the text of the
  English Standard Version. Its publisher's terms forbid it, including processing by AI
  systems. The site shows the Berean Standard Bible (public domain) and links out to
  esv.org. Scripture a preacher reads aloud stays in the transcript as spoken. Do not
  suggest YouVersion or bible.com either.
- **It must stay free to run.** Do not add a paid service, a server or a database.
- **Secrets stay out of the repository.** Never commit, print or send a key, password or
  sign-in code. `.env` at the top of the repository holds keys for local runs and is
  ignored by git.
- **Use only what is in the transcript.** A summary or description adds no doctrine, quote
  or detail the preacher did not say. Never reword a sermon's title.
- **Never change a published sermon's id.** Links to its page would break.
- **Check before you push.** From `tools/sermon-index`, run
  `uv run python -m sermons.check`. Push only when it reports 0 errors.
- **Do not send people's personal details** (names, email addresses) to outside services.

## Leave the tools alone

Do not edit anything in `tools/`. An update replaces those files, and your change would be
lost or would block the update. To change how the site looks, use `church.toml` and
`branding/`. If a tool is wrong or cannot do what the church needs, tell a person, with
the command you ran and what it printed.

## When to stop and ask a person

- A command fails and its message does not say how to fix it.
- Something about a sermon looks wrong: the speaker credited does not sound like the one
  preaching, the passage does not match what was read, the recording stops early. Report
  it; do not correct it yourself.
- You would have to guess a title, speaker, passage or date.
- Anything would be deleted, or anything already published would change.

Say plainly what you did, what you checked and what you did not check.

## Updating the tools

See `docs/updating.md` and `CHANGELOG.md`. When a merge has conflicts:
`church.toml`, `data/`, `branding/` and the schedule in `.github/workflows/site.yml` are
the church's; everything in `tools/` and `docs/` is the project's.

## Working on the tools themselves

This file is for a church's agent. The people who maintain the tools keep their notes and
decisions in a separate, private repository (`solafide-dev/agents`), so that none of it
lands in a church's copy.
