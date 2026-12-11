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
**Use this template**, then **Create a new repository**. Name it something like
`sermons`, and keep it **public** (free hosting requires it).

## 2. Describe your church in `site.toml`

Open `site.toml` in your new repository. It is the only file you need to edit, and every
setting in it is explained beside it. The ones that matter first:

- `[church]`: name, town, website and time zone.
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

Put the address you chose in `[site] url` in `site.toml`.

## 6. Bring in your sermons

- **A few sermons, from a podcast:** open the **Actions** tab, choose **Sync, transcribe
  and deploy**, and press **Run workflow**. Each run handles up to three sermons.
- **A back catalogue, or a YouTube playlist:** follow [The first backfill](backfill.md) on
  your own computer, then push.

When the run finishes, the site is live.

## 7. Leave it running

From here new sermons arrive without your help (podcast) or with one command a week
(YouTube). See [Week to week](weekly.md).

## What has and has not been tested

This is young software. Tested: a podcast archive of about 370 sermons, a YouTube playlist
of 22, local transcription on an NVIDIA card, publishing to GitHub Pages with a custom
address. Not yet tested: the scheduled workflow since the tool was made general, Cloudflare
Pages as a host, the `paper` and `bold` themes beyond building, and replacement templates.
If something here is wrong, please open an issue.
