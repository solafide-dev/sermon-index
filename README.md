# Sermon Indexer

Turns a church's sermons into a searchable archive. Point it at a podcast feed or a YouTube
playlist and it builds a website where every sermon has:

- a full transcript, with the player jumping to any sentence you click
- a short summary and a list of topics
- every Scripture reference found and linked, with the passage shown on the page
- search across every word ever preached, and browsing by book of the Bible, topic and speaker

It is built for churches without a budget for this. The site is plain files hosted free on
GitHub Pages. There is no server and no database. Audio and video are never copied; they
play from the podcast host or from YouTube. Transcription runs on your own computer or on
GitHub's, and summaries use Google's free Gemini tier.

This repository is the starter a church copies. It holds the church's settings, its
sermons and its branding at the top, and the tools that work on them in `tools/`:

| Path | What it is |
| --- | --- |
| `church.toml` | Every setting for your church. The one file you edit. |
| `data/` | Your sermons: details, transcripts and summaries, one small file each. |
| `branding/` | Your logo, icons and any styling of your own. |
| `tools/sermon-index/` | The tool that gathers sermons and builds the website. |
| `AGENTS.md` | Instructions for an AI agent working in your repository. |
| `CHANGELOG.md` | What changed in each version. |

## Setting one up

Start with **[Getting started](tools/sermon-index/docs/getting-started.md)**. The same guides are published
at [solafide.dev/sermon-index](https://solafide.dev/sermon-index/). In order:

| Guide | What it covers |
| --- | --- |
| [Getting started](tools/sermon-index/docs/getting-started.md) | What you need, what it costs, and the steps from nothing to a live site. |
| [Sermon sources](tools/sermon-index/docs/sources.md) | Podcast feed or YouTube playlist, and what each needs from you. |
| [The first backfill](tools/sermon-index/docs/backfill.md) | Transcribing and summarizing your existing sermons on your own computer. |
| [Week to week](tools/sermon-index/docs/weekly.md) | How new sermons get onto the site once it is running. |
| [Look and branding](tools/sermon-index/docs/look.md) | Themes, colours, fonts, logo, cards or rows, and your own CSS. |
| [Fixing things](tools/sermon-index/docs/fixing-things.md) | Correcting a speaker, passage, summary or transcript; hiding a sermon; topics. |
| [Updating](tools/sermon-index/docs/updating.md) | Picking up improvements to the tools later. |
| [The data format](tools/sermon-index/docs/data-format.md) | The sermon files, for anyone writing a tool or agent that adds to them. |

Everything about your church lives in one file, [`church.toml`](church.toml). You should not
need to change any code.

## How it works

Run from `tools/sermon-index`:

| Step | Command | What it does |
| --- | --- | --- |
| Sync | `uv run python -m sermons.sync` | Reads the feed or playlist and writes one file per sermon to `data/sermons/`. |
| Transcribe | `uv run python -m sermons.transcribe` | Transcribes each sermon that has no file in `data/transcripts/`, with [faster-whisper](https://github.com/SYSTRAN/faster-whisper). The audio is deleted afterwards. |
| Summarize | `uv run python -m sermons.summarize` | Writes a summary, topics and timed sections to `data/summaries/`. |
| Check | `uv run python -m sermons.check` | Checks the settings and every data file. Changes nothing. |
| Build | `uv run python -m sermons.build` | Renders the site into `dist/` and indexes it with [Pagefind](https://pagefind.app). |

Every step only does the work that is missing, so each is safe to run again. A GitHub
Actions workflow runs them on a schedule and publishes the site. An AI agent can do the
gathering in its place; `[weekly] run_by` in `church.toml` says which.

## Scripture text

The site shows passages from the [Berean Standard Bible](https://berean.bible), which is
in the public domain. The King James Version is included too, and any Bible you have the
right to use can be added in the same format. A link out to another translation's own
website is a setting. Copyrighted translations such as the ESV are not stored, shown or
processed.

## For developers and agents

[AGENTS.md](AGENTS.md) is for an agent working in a church's repository.
[tools/sermon-index/AGENTS.md](tools/sermon-index/AGENTS.md) describes the site builder's
code and its rules. Tests: `uv run pytest` in `tools/sermon-index`.

Made by [solafide.dev](https://solafide.dev).
