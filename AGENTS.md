# AGENTS.md

Standing instructions for agents working in this repo. To help someone set up a site for
their church, follow the guides in `docs/`, starting with `docs/getting-started.md`.

## What this is

A static-site generator that turns a church's sermons (a podcast RSS feed or a YouTube
playlist) into a searchable archive: full transcripts, AI summaries, topics, a Scripture
index, and a player that jumps to the moment a passage or phrase was spoken. No server and
no database. Hosted on GitHub Pages, rebuilt by GitHub Actions. Audio and video are never
stored; they play from the podcast host or from YouTube.

It is a template: each church copies the repo and edits `site.toml`. `notes/decisions.md`
records what has been decided, tested and set aside. Read it before proposing changes to
the tool itself.

## Stack

Python 3.12 managed with uv, Jinja2 templates, yt-dlp for YouTube (with deno, which uv
installs with it), faster-whisper (`large-v3-turbo`) for transcription, Gemini free tier for summaries, Pagefind for client-side search, plain CSS
and vanilla JS. No front-end framework and no build tooling beyond Python; keep it that way
unless the maintainer asks otherwise.

## Commands

```sh
uv sync                                        # CPU only
uv sync --extra gpu                            # with CUDA libraries for an NVIDIA GPU
uv run pytest                                  # tests
uv run python -m sermons.sync                  # feed or playlist -> data/sermons/
uv run python -m sermons.transcribe --limit 1  # audio -> data/transcripts/
uv run python -m sermons.summarize --only <id> --dry-run
uv run python -m sermons.build                 # -> dist/, then Pagefind
uv run python -m sermons.build --no-pagefind   # faster, no search index
uv run python -m http.server -d dist 8000      # view the built site
```

Every step only does missing work, so each is safe to run again. `--only <id>` on
transcribe and summarize overwrites that sermon's file.

Note: `summarize --dry-run` still calls the model; it only skips saving. With a key in
`.env` it spends quota. To check a prompt without a call, use `system_text()` and
`sermon_prompt()` from `sermons.summarize` in a short script.

## Working on another church's site

`SERMONS_HOME` points every command at a folder outside the repo that holds that church's
`site.toml`, `data/` and `dist/`. The default is the repo itself. The Bibles (`data/bible/`)
and `.env` are always read from the repo.

```sh
SERMONS_HOME=../sermon-index-sites/pursuit uv run python -m sermons.sync
```

Use this for test churches so their data is never committed here. The repo's own `data/`
should hold only `bible/` and `topics.json`.

## YouTube sources

- Sync lists the playlist, then asks YouTube about each new video only, with a pause
  between requests. Private, deleted, members-only, upcoming and live videos are skipped
  and tried again next run.
- Transcribe downloads the audio with yt-dlp, runs Whisper, and deletes the audio.
  YouTube's own captions are not used.
- **YouTube refuses video requests from GitHub Actions and other hosted servers.** Only
  the playlist listing works there. Sync and transcribe for a YouTube source need a home
  or office connection: a local run, or a Tailscale exit node in CI (not built yet). When
  a request is refused, the sermon is left pending and the run carries on.
- The sermon page shows a YouTube embed. `sermon.js` wraps the `<audio>` element and the
  embed in one small player interface. If the browser will not start the video from a
  click on the transcript, the video is left ready at that time and scrolled into view
  for the viewer to press play.
- A YouTube record has `youtube_id` and an empty `audio_url`. Older records need no change.

## Settings

Everything church-specific is in `site.toml` at the repo root: church name and town, site
title and URL, wordmark, colours, fonts, the source (RSS feed and "listen on" link), the
displayed Bible and the link out, transcription and inference providers and models, and
summary preferences. Code reads it with `sermons.config.settings()`. Do not hard-code a
church's details anywhere else. A missing file, a missing required key or an unknown
provider stops with a plain message.

Look: `[branding] theme` picks a preset from `sermons/themes.py`; `[branding.style]` sets
the sermon list style (rows or cards), corner radius, label shape, letter case, logo height
and page width; `[branding] stylesheet` adds a church CSS file; `[branding] templates`
names a folder of replacement page templates. Prefer these over editing `style.css` or the
built-in templates for one church, so template updates keep merging cleanly.

Branding files: `[branding] assets` names a folder (relative to the site folder) whose
files are copied over `sermons/static/` in the build: `favicon.svg`, `favicon.ico`,
`apple-touch-icon.png`, `share.png` and the logo. `[branding] logo` is the header logo's
file name. The Speakers page, nav link and search filter appear only when more than one
person has preached.

Paths stay in `sermons/__init__.py`. Defaults for optional keys are in `sermons/config.py`.
If you add a key, give it a default there, document it in `site.toml`, and bump `schema`
only for a change that old files cannot be read with.

Three pluggable parts, each a small package with a `PROVIDERS` dict (name in `site.toml`
to module) and one implementation so far:

- `sermons/sources/`: `rss` and `youtube`. A source returns the sermon records sync
  writes, and fetches a sermon's audio for transcription.
- `sermons/transcription/`: `whisper`. Returns `duration` and sentence `segments`.
- `sermons/inference/`: `gemini` and `agent`. `generate(system, prompt) -> str`. With
  `agent`, summarize writes prompts to `.agent/` in the site folder and waits; an agent
  writes each answer beside its prompt; summarize is then run again. Tasks (only
  `summarize` today) can have their own provider and model.

Run `uv run pytest` and a build after changing code. A build with `--no-pagefind` is enough
to catch template errors; run the full build before saying search works.

## Layout

| Path | Contents |
| --- | --- |
| `site.toml` | All church settings (see Settings above). |
| `sermons/__init__.py` | Path constants only, including `SERMONS_HOME`. |
| `sermons/config.py` | Reads and checks `site.toml`; defaults; `secret()` reads keys from the environment or `.env`. |
| `sermons/sync.py` | Writes sermon records from the source; parses speaker and passage from the description. |
| `sermons/sources/` | Sermon sources. `rss.py` reads a podcast feed; `youtube.py` reads a playlist with yt-dlp. |
| `sermons/transcribe.py` | Gets audio from the source and transcribes it, resumable. |
| `sermons/transcription/` | Transcription providers. `whisper.py` (faster-whisper); the Whisper hint is built from `site.toml`. |
| `sermons/summarize.py` | Summary, topics and timed sections; builds the prompt from `site.toml`. |
| `sermons/inference/` | Language-model providers. `gemini.py`. |
| `sermons/build.py` | Renders every page, applies colours and fonts to `style.css`, overlays the church's assets, writes `latest.json`, runs Pagefind. |
| `sermons/bible.py` | Scripture reference parser. References are parsed at build time, never stored. |
| `sermons/readings.py` | Detects Scripture read aloud, by comparing against the translations in `[bible] match` (BSB, KJV, ASV). |
| `sermons/topics.py` | Reads the topic list and the tags the summarizer returns. |
| `sermons/fetch_bible.py` | Downloads the three public-domain Bibles to `data/bible/`. |
| `sermons/templates/`, `sermons/static/` | Jinja templates, `style.css`, `search.js`, `sermon.js`, icons, share image. |
| `data/` | `sermons/`, `transcripts/`, `summaries/` (one JSON file per sermon), `topics.json`, `overrides.json`, `bible/`. |
| `tests/` | pytest tests for the reference parser, the reading detection, the config loader, the YouTube source, transcribe's handling of failed downloads, and `SERMONS_HOME`. |
| `.github/workflows/site.yml` | Sync, transcribe, summarize, commit data, build, deploy to Pages. |

A sermon id is `<date>-<title-slug>` and is the file name in every `data/` folder.

## Rules that must not be broken

- **No ESV text, anywhere.** Do not store, display, fetch or process it. Crossway's terms
  forbid it, including processing by AI systems. The site shows the Berean Standard Bible
  (public domain) and links out to esv.org. Do not suggest YouVersion or bible.com either;
  the maintainer has ruled them out.
- **It must stay free to run.** GitHub Pages, GitHub Actions and the Gemini free tier. Do
  not add a paid service, a server or a database.
- **Never spend the Gemini quota on a push.** In the workflow, transcribe and summarize run
  only on the schedule or a manual run, never on `push`. Keep that condition.
- **A failed summary must not block a deploy.** The summarize step is `continue-on-error`.
- **Secrets.** `.env` in the project root holds `GEMINI_API_KEY` for local runs. It is
  ignored by git. Never commit it, print it or send it anywhere. In CI the key is a
  repository secret with the same name.
- **Summaries use only what is in the transcript.** No added doctrine, quotes or details.
  The same pass may trim a title (remove a Scripture reference or the church's name) and
  name the anchor passage or mark the sermon topical; it must not reword a title. With
  `[summarize] title_from = "image"` it may instead copy the title shown in the sermon's
  picture; it must not compose one.
- **Do not send the maintainer's personal details** (name, email) to outside services.

## Working with the maintainer

- A question or a musing is not a go-ahead. Answer it, give the trade-offs and a
  recommendation, then wait. Act on explicit instructions.
- Keep replies short and turns fast.
- Commit or push only when asked.
- Say plainly what was checked and what was not.
