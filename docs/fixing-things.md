# Fixing things

A sermon's id is its date and title, such as `2021-02-14-church-membership`. It is the
file name in each `data/` folder and the last part of the sermon's address on the site.

Make the change, push, and the site rebuilds. Entries in `data/overrides.json` are applied
by the sync step, so they show after the next scheduled run (or run the workflow by hand,
or run `uv run python -m sermons.sync` yourself before pushing).

## Speaker or passage is wrong

Best fixed at the source: edit the episode's description (see
[Sermon sources](sources.md)). To correct it here instead, add an entry to
`data/overrides.json`:

```json
{ "2021-02-14-church-membership": { "speaker": "John Smith", "passage": "Hebrews 10:24-25" } }
```

## A sermon should not appear

```json
{ "2021-02-14-church-membership": { "hidden": true } }
```

## A recording is incomplete

A `transcript_note` entry in `data/overrides.json` adds a bracketed note at the end of
that sermon's transcript.

## A summary or transcript is wrong

Edit its file in `data/summaries/` or `data/transcripts/`, or make it again:

```sh
uv run python -m sermons.summarize --only <sermon-id>
uv run python -m sermons.transcribe --only <sermon-id>
```

Whisper mishears names it has not seen. List your preachers and any unusual words in
`[transcription] hint` in `church.toml` before a big run.

## Topics

The list of topics is `data/topics.json`: each has a name, a one-line description and
synonyms, in groups. The summary step tags each sermon from that list, and may add one new
topic to the "Other" group when nothing fits. Edit the file to suit your church before the
first summaries if you can. To rename or merge topics later, edit the file and the
`topics` lists in `data/summaries/`.

## Scripture

References are found afresh at every build, in the sermon's details and its transcript,
so nothing about them is stored. The passage text shown is the translation named in
`[bible] display`: `bsb` (Berean Standard Bible) or `kjv`, both public domain. Another
Bible can be added as `tools/sermon-index/bible/<name>.json` in the same format, if you have the right
to publish it. Do not add a copyrighted translation without its publisher's permission.

`[bible.link]` adds a link to read each passage on another site.

## Showing the latest sermon on the church website

Every build writes `latest.json` at the top of the site, with the newest sermon's title,
date, speaker, passage, summary and address. The church's own website can read it.
