# The first backfill

Transcribing years of sermons is too much for GitHub's free machines, and for a YouTube
source it cannot happen there at all. So the first run happens on your own computer.
You do this once.

## Set up

1. Install [git](https://git-scm.com) and [uv](https://docs.astral.sh/uv/). uv installs
   the right Python and everything else.
2. Get your repository and install:

   ```sh
   git clone https://github.com/<your-account>/<repository>.git
   cd <repository>/tools/sermon-index
   uv sync                # any computer
   uv sync --extra gpu    # instead, on a computer with an NVIDIA graphics card
   ```

   Every command in these guides is run from that `tools/sermon-index` folder.

   If you installed with `--extra gpu`, add `--extra gpu` after `uv run` in the commands
   below (`uv run --extra gpu python -m ...`), or uv removes the graphics libraries again.

## 1. Find the sermons

```sh
uv run python -m sermons.sync
```

This writes one small file per sermon into `data/sermons/`.

## 2. Transcribe

```sh
uv run python -m sermons.transcribe --limit 1    # try one first
uv run python -m sermons.transcribe              # then the rest
```

Each sermon's audio is downloaded, transcribed and deleted. You can stop at any time and
run it again; it carries on where it left off.

How long it takes depends on the computer. With a mid-range NVIDIA card, a 25-minute
sermon takes well under a minute, and 22 sermons (8 hours of audio) took 11 minutes.
Without one, expect something nearer the length of the audio itself, so leave it running
overnight. The first run also downloads the Whisper model (about 1.6 GB).

## 3. Summarize

Two ways. Both write a summary, topics and a title tidy-up for each sermon, using only
what is in the transcript.

**With a Gemini key (the default).** At the top of your repository, copy `.env.example` to `.env` and put your key in it.
`.env` is never committed.

```sh
uv run python -m sermons.summarize --limit 3     # try a few
uv run python -m sermons.summarize               # then the rest
```

The free tier allows a limited number of requests a day. When it runs out the command
stops; run it again the next day and it carries on.

**With a coding agent, and no key.** If you already pay for Claude Code or similar, set

```toml
[inference]
provider = "agent"
model = "claude-sonnet"   # only a label saved with each summary
```

Run `uv run python -m sermons.summarize`. It writes each prompt to a file in `.agent/`
and stops. Ask your agent to answer every `.prompt.md` file there by writing a
`.response.md` file beside it containing the answer and nothing else. Run the command
again and the answers are read in. Delete `.agent/` when done. Set the provider back to
`gemini` afterwards if you want GitHub to summarize new sermons by itself.

## 4. Look at it

```sh
uv run python -m sermons.build
uv run python -m http.server -d ../../dist 8000
```

Open <http://localhost:8000>. See [Fixing things](fixing-things.md) for corrections and
[Look and branding](look.md) to make it yours.

## 5. Publish

```sh
git add data church.toml
git commit -m "Add sermons, transcripts and summaries"
git push
```

GitHub rebuilds and publishes the site within a few minutes of every push.
