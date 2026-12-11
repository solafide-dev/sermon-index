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

An example: [pursuit.solafide.dev](https://pursuit.solafide.dev), built from a YouTube
playlist ([its repository](https://github.com/solafide-dev/sermon-index-pursuit)).

## Setting one up

Start with **[docs/getting-started.md](docs/getting-started.md)**. The same guides are published
at [solafide.dev/sermon-index](https://solafide.dev/sermon-index/). In order:

| Guide | What it covers |
| --- | --- |
| [Getting started](docs/getting-started.md) | What you need, what it costs, and the steps from nothing to a live site. |
| [Sermon sources](docs/sources.md) | Podcast feed or YouTube playlist, and what each needs from you. |
| [The first backfill](docs/backfill.md) | Transcribing and summarizing your existing sermons on your own computer. |
| [Week to week](docs/weekly.md) | How new sermons get onto the site once it is running. |
| [Look and branding](docs/look.md) | Themes, colours, fonts, logo, cards or rows, and your own CSS. |
| [Fixing things](docs/fixing-things.md) | Correcting a speaker, passage, summary or transcript; hiding a sermon; topics. |
| [Updating](docs/updating.md) | Picking up improvements to the tool later. |

Everything about your church lives in one file, [`site.toml`](site.toml). You should not
need to change any code.

## How it works

| Step | Command | What it does |
| --- | --- | --- |
| Sync | `uv run python -m sermons.sync` | Reads the feed or playlist and writes one file per sermon to `data/sermons/`. |
| Transcribe | `uv run python -m sermons.transcribe` | Transcribes each sermon that has no file in `data/transcripts/`, with [faster-whisper](https://github.com/SYSTRAN/faster-whisper). The audio is deleted afterwards. |
| Summarize | `uv run python -m sermons.summarize` | Writes a summary, topics and timed sections to `data/summaries/`. |
| Build | `uv run python -m sermons.build` | Renders the site into `dist/` and indexes it with [Pagefind](https://pagefind.app). |

Every step only does the work that is missing, so each is safe to run again. A GitHub
Actions workflow runs them on a schedule and publishes the site.

## Scripture text

The site shows passages from the [Berean Standard Bible](https://berean.bible), which is
in the public domain. The King James Version is included too, and any Bible you have the
right to use can be added in the same format. A link out to another translation's own
website is a setting. Copyrighted translations such as the ESV are not stored, shown or
processed.

## For developers and agents

[AGENTS.md](AGENTS.md) describes the code and its rules. [notes/decisions.md](notes/decisions.md)
records what has been decided, tested and set aside. Tests: `uv run pytest`.

Made by [solafide.dev](https://solafide.dev).
