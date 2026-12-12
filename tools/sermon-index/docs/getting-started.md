# Getting started

This takes you from nothing to a live, searchable sermon archive for your church.

## What you need

- **Your sermons online already**, as a podcast (Spotify for Creators, Buzzsprout, Subsplash
  and most others give you an RSS feed) or as a YouTube playlist. See
  [Sermon sources](sources.md) for the difference; a podcast feed is the easier of the two.
- **A free GitHub account.** GitHub stores the project and hosts the site.
- **A free Gemini API key** from [Google AI Studio](https://aistudio.google.com/apikey), for
  the summaries. (Or a coding agent such as Claude Code; see [the backfill guide](backfill.md).)
- **A computer for the first run**, if you have more than a handful of past sermons. Any
  computer works; one with an NVIDIA graphics card is far faster.
- Some comfort with editing a text file and running a few commands. If that is not you, a
  coding agent can follow these guides for you: open the project in it and ask it to set
  up the site for your church.

## What it costs

Nothing. GitHub Pages, GitHub Actions and the Gemini free tier cover it, as long as your
repository is public. A custom address such as `sermons.yourchurch.org` is free if the
church already owns its domain.

## 1. Make your copy

On the [project's GitHub page](https://github.com/solafide-dev/sermon-index), press
**Fork**. Choose your own account, or better, a free GitHub organisation made for your
church, so the site belongs to the church and not to one person. Name the copy something
like `sermons`. A fork is public, which free hosting requires.

A fork keeps its link to this project, so later improvements arrive with one button
(see [Updating](updating.md)).

GitHub switches workflows off in a new fork. Open the **Actions** tab of your copy and
press the button to enable them.

## What is in your copy

| Path | What it is |
| --- | --- |
| `church.toml` | Every setting for your church. The one file you edit. |
| `data/` | Your sermons: one small file each for the details, the transcript and the summary. |
| `branding/` | Your logo, icons and any styling of your own. |
| `tools/` | The tools that work on the above. `tools/sermon-index/` builds the website. You should not need to change anything in here. |

## 2. Describe your church in `church.toml`

Open `church.toml` in your new repository. It is the only file you need to edit, and every
setting in it is explained beside it. The ones that matter first:

- `[church]`: name, town, website and time zone.
- `[weekly]`: who gathers new sermons each week. Leave it as `"actions"` unless an AI
  agent will run things for you; see [Week to week](weekly.md).
- `[site]`: the site's title and its public address (see step 5).
- `[branding]`: the name in the header. Leave the look for later; see
  [Look and branding](look.md).
- `[source]`: your podcast feed or YouTube playlist. See [Sermon sources](sources.md).
- `[bible.link]`: an optional link out to the translation your church reads from.

## 3. Add your Gemini key

In your repository on GitHub: **Settings → Secrets and variables → Actions → New
repository secret**. Name it `GEMINI_API_KEY` and paste the key. Never put the key in a
file that gets committed.

## 4. Turn on the website

**Settings → Pages → Build and deployment → Source: GitHub Actions.**

## 5. Choose the address

Without doing anything, the site is served at `https://<your-account>.github.io/<repository>/`.
To use your own address instead:

1. With whoever manages the church's domain, add a `CNAME` record for `sermons` pointing
   at `<your-account>.github.io`. (On Cloudflare, set it to "DNS only".)
2. In **Settings → Pages → Custom domain**, enter `sermons.yourchurch.org` and, once the
   certificate is ready, tick **Enforce HTTPS**.

Put the address you chose in `[site] url` in `church.toml`.

## 6. Bring in your sermons

- **A few sermons, from a podcast:** open the **Actions** tab, choose **Gather sermons and
  publish the site**, and press **Run workflow**. Each run handles up to three sermons.
- **A back catalogue, or a YouTube playlist:** follow [The first backfill](backfill.md) on
  your own computer, then push.

When the run finishes, the site is live.

## 7. Leave it running

From here new sermons arrive without your help (podcast), with one short job a week
(YouTube), or through an AI agent that does the work for you. See [Week to week](weekly.md).

## What has and has not been tested

This is young software. Tested: a podcast archive of about 370 sermons, a YouTube playlist
of 22, local transcription on an NVIDIA card, publishing to GitHub Pages with a custom
address. Not yet tested: the workflow since the project was rearranged into `tools/`,
a site run by an agent (`[weekly] run_by = "agent"`), Cloudflare Pages as a host, the
`paper` and `bold` themes beyond building, and replacement templates.
If something here is wrong, please open an issue.
