# Decisions and findings

A running record of what the maintainer has decided, what was tested, and what is still
open. Add to it as things are settled. It is for people and agents working on the tool itself; the guides for churches are in
`docs/`.

## Guiding principles

- Churches have little money. Prefer free, then cheap. Never accept a bad design to save
  money.
- Everything a church might swap is pluggable and set in config: content sources,
  transcription, inference (any LLM or other model), Bible translations.
- Simple beats clever. Chained fallbacks and special cases need a strong reason.
- Two documented paths: an **initial local backfill** on someone's own machine, and a
  **weekly run going forward**.
- Keep notes and documentation current as part of the work, including a clear `AGENTS.md`.

## Decided (2026-12-11)

| Topic | Decision |
| --- | --- |
| Reuse model | A plain template repo. Each church gets a full copy and merges upstream changes (an agent can help). Thin "engine plus church repo" split was rejected as cumbersome. |
| Config | One `site.toml` with a schema version, plus a `migrate` command so config and data carry forward between versions. |
| Hosting | Must work on GitHub Pages or Cloudflare Pages. |
| Default branch | `main`. |
| Church data | None in this repo. The first church's archive stays in that church's own repo. |
| Bibles | BSB is the default displayed translation, KJV ships as an option, and any Bible in the same JSON format can be configured. No ESV text (see `AGENTS.md`). |
| Sources | Pluggable. RSS (existing) and YouTube playlists. |
| Transcription | Pluggable interface; Whisper (faster-whisper) is the only provider for now. YouTube captions were dropped, and so were chained fallbacks. Gemini reading YouTube URLs was rejected. |
| Inference | Pluggable per task (summary, sermon boundaries, metadata parsing). Planned providers: `gemini`, `anthropic`, `openai-compatible` (GPT, Grok, OpenRouter, local Ollama or LM Studio), and `agent` (prompts written to files for a coding-agent session to answer). |
| Sermon boundaries | A feature flag. Finds where the sermon starts and stops in a full-service recording, so songs are not indexed and playback starts at the sermon. |
| Metadata parsing | Configurable patterns for title and description, with an optional LLM fallback. |
| YouTube weekly runs | Need a local run or a Tailscale exit node (see findings). This must be stated in the setup guide for the YouTube path. |
| Hosted agents (Grok, ChatGPT, Claude scheduled tasks) | Another place to run the weekly command, not a way to read videos. No vendor-specific code. |

## Decided: one church repo with tools inside it (2026-12-11, not built)

Agreed in discussion after a spec for a bot-run "sermon publisher" was reviewed. Nothing
here is built yet. Planned order: restructure this repo, migrate the first church with its
look and setup unchanged, then try the bot workflow on it.

| Topic | Decision |
| --- | --- |
| Shape | One upstream repo that is the starter a church copies: `church.toml`, `AGENTS.md`, `data/`, `branding/`, and `tools/` holding each tool. The site builder (today's sermon-index code) becomes one tool in `tools/`, built for this data. |
| Reuse model | Unchanged: a church keeps a full copy and merges upstream changes; a person or agent resolves conflicts. A separate data repo and one upstream repo per tool were both considered and dropped as more to keep in step. |
| Change log | Kept carefully, so merging a new version or a new tool is easy. |
| Settings | `church.toml` replaces `site.toml`, with a section per tool. It says who does the weekly work: `actions` (podcast feed or playlist, Whisper, Gemini, all in GitHub Actions, no agent) or `agent` (a bot does the work and pushes; the workflow only builds and deploys). The workflow reads it and skips what the mode does not use. |
| Data format | Written down, with a `check` command, so any tool can write it. The sermon record is the state: it keeps the original file name and each destination's link, so nothing is processed twice. |
| Agent guides | A short `AGENTS.md` at the top of the church repo points to each tool's guide. Guides are written once beside the tool; publishing them on solafide.dev from those files is to be worked out later. |
| Bot publishing | A guide, not upload code. For YouTube, Facebook and Spotify the rule is: use a connector the church can authenticate, or the bot's own browser with a saved login, and keep notes on how it was done. Setup is an interview: the bot asks how each step should work and may propose a better way. Suggested base: a church-owned mailbox that owns every account, with the bot allowed to read it for sign-in codes. |
| Bot transcription | Whisper `large-v3` family, as here. Speed on a bot's machine without a graphics card is not measured. |
| Both paths keep a guide | The `actions` path (how the first church runs) stays documented beside the `agent` path. |

This reopens three items under "Considered and set aside": the platform of small pieces,
the cloud-folder source (the bot's intake folder, now with YouTube as the public player),
and uploading recordings by hand. The maintainer raised them.

The first church's live repo predates `site.toml`: its settings are in its code, and it
holds 373 sermons. Moving it is a migration, to be checked by building old and new side by
side and comparing pages. Its "Save transcript as PDF" button and print layout were
brought into this repo on 2026-12-11.

## Built: config extraction (2026-12-11)

- `site.toml` holds every church setting, with `schema = 1`. `sermons/config.py` reads it
  with `tomllib`, fills in defaults and checks required keys and provider names. Errors
  are one plain line, with no traceback.
- The first church's values were the reference example in `site.toml` at the time. With them the
  built site is the same as before, except one line on each sermon page: the pop-up's
  link out now carries its URL pattern and label as data attributes, and `sermon.js`
  reads them.
- Colours and fonts: `[branding.colors]` and `[branding.fonts]` replace the matching
  variables in the `:root` blocks of `style.css` at build time. The defaults are the
  values already in `style.css`.
- Church assets: `[branding] assets` names a folder whose files are copied over
  `sermons/static/` in the build. Not tried with a real folder yet.
- Providers: `sermons/sources/` (`rss`), `sermons/transcription/` (`whisper`) and
  `sermons/inference/` (`gemini`). Each has a `PROVIDERS` dict from name to module. An
  inference provider is `generate(system, prompt) -> str`, so `summarize.py` does not
  know which one it uses.
- The Whisper hint is built from the church name and town, plus an optional extra hint.
- The summary prompt takes the preacher preference from `[summarize]`. Its example
  summaries no longer name anyone.
- `[features]` exists but is empty: there were no feature toggles in the code.
- The YouTube spike workflow is deleted.

## Built: YouTube source (2026-12-11)

- `[source] type = "youtube"` with `playlist` (id or URL) and an optional default
  `speaker`. Read with yt-dlp; uv installs deno with it, which yt-dlp needs for YouTube.
- Sync asks YouTube only about videos with no record yet. Unavailable videos are counted
  and skipped. If YouTube refuses a request, sync stops asking and says how many are left.
- The passage comes from a Scripture reference in the title when there is one. Neither
  test church names the speaker in its metadata, so speaker is empty unless set in config.
- A source now also fetches audio (`fetch_audio`), so transcribe does not know where audio
  comes from. A failed download leaves that sermon pending and the run continues.
- The sermon page shows a YouTube embed on the youtube-nocookie.com host. All
  jump-to-time controls go through one player interface in `sermon.js`.
- `SERMONS_HOME` runs every command against a site folder outside the repo. The Pursuit's
  site was first built that way.
- Tested on The Pursuit: 22 of 40 playlist entries are available and synced; two
  27-minute videos were transcribed locally; the site builds and the pages render.
- The first church's build is unchanged apart from `sermon.js` and `style.css`.

## Built: logo and single-speaker sites (2026-12-11)

- `[branding] logo` names an image in `sermons/static/` or the church's assets folder. It
  is shown in the header. Empty means no logo. The reference site uses `mark.svg`.
- `[source] speaker` now fills in at load time for any sermon with no speaker, so it
  applies to records already on disk.
- When one person (or no one) has preached every sermon, the Speakers page, its nav link
  and the speaker filter in search are left out. The name still shows on each sermon.
- The Pursuit test site is branded as "The Pursuit Church", with a logo, icons and gold
  accent taken from its YouTube channel picture, and James Hamby as the speaker.

## Built: agent inference provider (2026-12-11)

- `[inference] provider = "agent"` lets a coding agent do the summaries with no API key.
  Summarize writes each prompt to `.agent/`, an agent writes each answer beside it, and a
  second summarize run reads them. `.agent/` is ignored by git.
- Used for The Pursuit's 22 sermons, answered by Claude Sonnet subagents.

## Built: title tidy-up, anchor passage and topical sermons (2026-12-11)

- The summary pass also returns a `Title:` line and an `Anchor:` line, saved in the
  summary file as `title`, and `anchor` or `topical: true`.
- Title: the given title with any Scripture reference and the church or programme name
  removed. It is accepted only if it uses no word the original lacks, so the model can
  trim a title but not write one. The sermon id keeps the original title.
- Anchor: the passage the sermon is preached from. It is used only when the sermon's own
  details give no passage; a passage from the feed or an override otherwise wins. The one
  exception: when the given passage is only a book or whole chapters ("Ephesians 6") and
  the anchor gives verses inside it ("Ephesians 6:10-20"), the more exact anchor is shown.
- A sermon with no passage that the model calls topical shows a "Topical" pill, and
  "Topical" is a choice in the search filter for sermon text.
- Summaries written before this have neither field and are unchanged.

## Built: per-church look (2026-12-11)

All set under `[branding]` in `site.toml`, so a church's site need not look like another's.

- `theme`: a ready-made look (`classic`, `midnight`, `paper`, `bold`) defined in
  `sermons/themes.py`. A church's own colours, fonts and style are laid over it.
- `[branding.style]`: `sermon_list` (`rows` or `cards`; cards show each sermon's picture
  in a grid on the home and All sermons pages), `radius`, `pills`, `wordmark_case`,
  `heading_case`, `logo_height` and `width`. Each maps to CSS variables in `style.css`.
- `stylesheet`: a CSS file in the assets folder, loaded last, for anything else.
- `templates`: a folder of the church's own page templates that replace built-in ones of
  the same name. Those pages stop picking up template updates.
- Colours on the header band now come from variables, so a light header works.
- The Pursuit uses `midnight`, cards, a wide page and a short `custom.css`.
- Not checked: the `paper` and `bold` themes have only been tested to build, not looked
  at in a browser. Template overrides are untested beyond the loader being wired in.

## Made ready to be public (2026-12-11)

- The first church's name, addresses, feed, preachers' names and logo were taken out of
  the settings, tests and images. `site.toml` now describes a made-up church, and the
  images in `sermons/static/` are a plain book mark.
- History was restarted from one commit, so earlier versions naming that church are not
  in the public repo.
- Guides for churches are in `docs/`. These notes moved to `notes/`.
- `.env` has never been committed. The history was searched for keys before publishing.

## Findings

**YouTube blocks GitHub Actions (tested 2026-12-11, run 48822914955).** From a hosted
runner, listing a playlist works. Video details, captions (yt-dlp and
youtube-transcript-api) and audio download all fail with "Sign in to confirm you're not a
bot". From a home connection all of them work.

**YouTube playback could not be confirmed in an automated browser (2026-12-11).** In
Chrome driven by Playwright, clicking a transcript time moved the video to the right
second but playback did not start, and after any seek the video stalled, even when
pressing YouTube's own play button. Playing from the start with YouTube's button worked.
This looks like YouTube limiting automated browsers, but it is not proven. Check
click-to-play by hand in a normal browser, on desktop and on a phone.

**Two test churches on YouTube (both gave permission):**

| | A church that posts full services | The Pursuit Church |
| --- | --- | --- |
| Videos | 249 | 40 listed, 18 unavailable |
| Shape | Full services, 58 to 88 minutes | Sermon only, about 27 minutes |
| Title | `Worship Service - Matthew 20:29-34 - Nov. 15, 2026` | Free-form |
| Description | Empty | Prose |
| Speaker in metadata | No | No |
| Sermon boundaries | Needed | Not needed |

## Open

- Tailscale exit node from Actions: not tested. Needs a tailnet, an exit-node device and an
  auth key in the repo secrets.
- How to tell the maintainer when the Tailscale route breaks (idea: the workflow opens a
  GitHub issue).
- How long Whisper takes on a full service on the free Actions CPU: not measured.
- The engine repo is private. GitHub Pages is free only for public repos.
- Untested idea for bringing in a backlog of audio files: Spotify for Creators has no bulk
  upload and no upload API, but its "switch hosting" import copies every episode from an
  RSS feed. A temporary feed generated from the files might work. Unknown whether it
  accepts a home-made feed, and whether it keeps the original dates.
- `latest.json` (for a church website's "latest sermon" card) could become a feature flag.
- A small command to make a church's icon set (favicons, share image, header logo) from
  one logo file would help. The Pursuit's were made with a one-off script.
- No licence file yet. Without one, nobody has permission to reuse the code.
- Cloudflare Pages is a goal but is not documented or tested; only GitHub Pages is.
- The scheduled workflow in this template is untested since it was reworked for any
  church. The Pursuit uses a simpler build-and-deploy workflow.

## Whole services: titles from pictures and sermon boundaries (2026-12-11)

Built while setting up the second test church, which posts whole services, all titled
"Worship Service - <passage> - <date>", with the sermon's title only in the thumbnail.

- `sync --limit N` adds at most N new sermons, to start with part of a back catalogue.
- `[summarize] title_from = "image"`: the summary pass is shown the sermon's picture and
  may copy a title from it ("Picture title:" line). Providers take an optional image.
  9 of 20 thumbnails had a sermon title; the rest showed only a series name, and fall
  back to the tidied video title (now also dropping dates and the service's name, and
  keeping the Scripture reference when nothing else is left). The Gemini image path is
  untested; only the agent provider has run it.
- `[features] sermon_only`: the summary pass names the sermon's start and end
  ("Sermon:" line). Both must be paragraph markers that were shown, at least five minutes
  apart. The page opens the player there, folds the rest of the service away, and leaves
  it out of search, the Scripture index and the length shown. A `sermon` entry in
  `data/overrides.json` wins. Sonnet found plausible boundaries in 20 of 20 services;
  four were checked by reading the words around them.
- Known limit: boundaries fall on paragraph starts, and a paragraph can run from the
  closing prayer into the announcements. Finer markers in the prompt would fix that.
- Still open for this kind of church: nothing names the preacher.

## To do: an agent does the weekly work (noted 2026-12-11)

The maintainer wants a second way to run a site, beside GitHub Actions: a general AI
agent keeps the church's repo and does each step when told to, on a schedule. The hope is
that a free agent can do it well enough, which fits "free to run". Not started.

- The agents in mind (Grok's bot, Muse, GPT's agent and the like) run on their own
  machines in the cloud, not on the church's computer. They keep a copy of the repo there.
- The `agent` inference provider is already most of the summarizing half: the agent
  answers prompt files, with no API key. It was used for both test churches.
- Planned pieces, agent-neutral: one command for the week that runs every step needing no
  thought and stops with plain instructions when it needs the agent; a check command that
  validates what the agent wrote before anything is committed; a runbook in `AGENTS.md`
  and `docs/` (weekly run, first backfill, what it may touch, when to stop and ask).
- YouTube: a cloud agent is on a datacenter address, so audio downloads will probably be
  refused as they are on GitHub. Untested per agent. Ideas: the agent walks the church
  through making a YouTube API key (fixes the listing, not the audio); the channel owner
  authorizes the agent so YouTube's own captions can be fetched as a fallback; audio from
  a podcast feed when the church has one; a home computer for the download only. A
  podcast-source church has none of these problems.
- First step when picked up: a spike with one such agent. Can its machine download one
  video, and how long does Whisper take there without a graphics card?
- A benefit beyond cost: an agent reading every sermon notices mistakes. With the first
  church, one noticed a sermon credited to one preacher that sounded like another, and
  was right. The runbook should ask the agent to report things like that to a person,
  not to change them itself.
- Quality has to be checked per model. "Use only what is in the transcript" is enforced
  by the prompt, not by code.

## Considered and set aside (2026-12-11)

The scope is: make the existing tool work for any church, and add YouTube. These ideas
were discussed and left out as feature creep. Do not build them without the maintainer
asking.

- **A sermon management platform** of small pieces (importers, media stores, publishers)
  around the git repo as a database. Too large a step for now.
- **Storing media** (Cloudflare R2, Internet Archive) and **publishing a podcast feed**.
  That turns the tool into a podcast host. Audio and video keep playing from where the
  church already put them.
- **A cloud-folder source** (Drive, Dropbox, Box, OneDrive) and **an upload page**. A
  folder gives transcription input but no public player, so it only helps as a sidecar to
  a source we cannot download from.
- **Several sources per church.** One `[source]` per site.
- **A church with only a pile of recordings** uploads them to YouTube or Spotify by hand
  first (YouTube's browser upload takes about 15 files at a time), then uses the tool.

## Build order

1. Done: config extraction into `site.toml`, with provider interfaces for sources,
   transcription and inference. The first church's data was the regression test.
2. Done, except a hand check of playback: YouTube source (yt-dlp audio into Whisper),
   tested locally on The Pursuit.
3. Next: sermon boundaries, tested on the church that posts full services.
4. Tailscale spike, and the agent-run week (see "To do" above).
5. Metadata patterns and LLM fallback.
6. `migrate`. (README and the setup guides in `docs/` are written.)
