# Week to week

`[weekly] run_by` in `church.toml` says who gathers new sermons:

- `"actions"` (the default): GitHub does it. The first two sections below.
- `"agent"`: an AI agent, or a person, does it and pushes. The third section.

## Podcast feed: nothing to do

Upload the sermon to your podcast as usual. The workflow in your repository
(`.github/workflows/site.yml`) checks the feed on Sunday afternoon and once a day, and for
each new sermon it transcribes, summarizes and publishes. To hurry it along, open the
**Actions** tab, choose **Gather sermons and publish the site** and press **Run workflow**.

The schedule is written in UTC near the top of that file and suits US Central time; change
the `cron` lines to suit yours.

Things worth knowing:

- Each run handles up to three new sermons, and does nothing if more than five are
  waiting. A bigger pile belongs in [a local backfill](backfill.md).
- If a summary fails (the free Gemini quota ran out, say), the sermon is published without
  one and the next run tries again.
- A push to the repository only rebuilds the site. It never transcribes or summarizes, so
  editing files cannot use up your Gemini quota.
- GitHub pauses scheduled workflows in a repository with no activity for 60 days, and
  emails you first. A weekly sermon keeps it awake.

## YouTube playlist: one short job after each sermon

YouTube does not let GitHub's servers fetch videos (see [Sermon sources](sources.md)), so
someone runs this on their own computer once the video is up:

```sh
git pull
cd tools/sermon-index
uv run python -m sermons.sync
uv run python -m sermons.transcribe
uv run python -m sermons.summarize
cd ../..
git add data
git commit -m "Add this week's sermon"
git push
```

The push publishes it. The computer needs the one-time set-up from
[the backfill guide](backfill.md).

If you leave out the summarize line and have a `GEMINI_API_KEY` secret set, the next
scheduled run on GitHub writes the summary instead.

A way for GitHub to do all of this through a home internet connection is planned.

## An agent does it

An AI agent with its own computer (or a person) can do the weekly work in place of
GitHub. Set

```toml
[weekly]
run_by = "agent"

[inference]
provider = "agent"
model = "the agent's name"   # only a label saved with each summary
```

GitHub then only checks the data and rebuilds the site when something is pushed. Its
schedule does nothing.

Each week the agent, working in its own copy of the repository:

```sh
git pull
cd tools/sermon-index
uv run python -m sermons.sync          # new sermons from the feed or playlist
uv run python -m sermons.transcribe
uv run python -m sermons.summarize     # writes a prompt for each new sermon to .agent/ and stops
```

It then answers each `.prompt.md` file in `.agent/` by writing a `.response.md` file
beside it, holding the answer and nothing else, and finishes:

```sh
uv run python -m sermons.summarize     # reads the answers
uv run python -m sermons.check         # must report 0 errors before anything is pushed
cd ../..
git add data
git commit -m "Add this week's sermon"
git push
```

The agent's instructions are in `AGENTS.md` at the top of the repository and in
`tools/sermon-index/AGENTS.md`. An agent's computer is usually in a data centre, so the
YouTube limit above applies to it too; a podcast feed has no such limit.

This path is new and has not been run by an agent on a live site yet. A guide for an
agent that also publishes the recording to YouTube, Spotify and Facebook is planned.

## If a sermon does not appear

1. **Actions** tab: did the last run succeed? Open it and read the step that failed.
2. Is the sermon in the feed or playlist yet, and public?
3. Run the steps on your own computer; the messages there say what is wrong.
