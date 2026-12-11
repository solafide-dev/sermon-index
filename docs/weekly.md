# Week to week

## Podcast feed: nothing to do

Upload the sermon to your podcast as usual. The workflow in your repository
(`.github/workflows/site.yml`) checks the feed on Sunday afternoon and once a day, and for
each new sermon it transcribes, summarizes and publishes. To hurry it along, open the
**Actions** tab, choose **Sync, transcribe and deploy** and press **Run workflow**.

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
uv run python -m sermons.sync
uv run python -m sermons.transcribe
uv run python -m sermons.summarize
git add data
git commit -m "Add this week's sermon"
git push
```

The push publishes it. The computer needs the one-time set-up from
[the backfill guide](backfill.md).

If you leave out the summarize line and have a `GEMINI_API_KEY` secret set, the next
scheduled run on GitHub writes the summary instead.

A way for GitHub to do all of this through a home internet connection is planned.

## If a sermon does not appear

1. **Actions** tab: did the last run succeed? Open it and read the step that failed.
2. Is the sermon in the feed or playlist yet, and public?
3. Run the steps on your own computer; the messages there say what is wrong.
