"""Write a short summary for each transcribed sermon that doesn't have one yet.

Summaries are stored in data/summaries/<id>.json and replace any summary from the feed.
The language model is set in site.toml ([inference]; this is the "summarize" task). The
default is the Gemini API (free tier), with its key in GEMINI_API_KEY or in .env.
"""

from __future__ import annotations

import argparse
import json
import sys
import re
import time

from . import DATA, TRANSCRIPT_DIR, inference
from . import topics
from .bible import find_refs
from .build import clock, paragraphs
from .config import settings
from .sync import load_sermons, write_json

SUMMARY_DIR = DATA / "summaries"

INSTRUCTIONS = """You write short summaries of sermons for a church's sermon archive.

Write 2 to 4 sentences (45 to 90 words) in plain prose that say what the sermon teaches
from its passage and what it calls listeners to do. Match the style of these examples:

- In this sermon on Luke 15, we look at the parables of the lost sheep, the lost coin and \
the lost son. It shows the joy in heaven over one sinner who repents and the danger of the \
older brother's resentment. The sermon calls listeners to receive grace humbly and to \
welcome others home as the Father does.
- In this sermon on Jonah 1, we see a prophet run from God's call and the Lord's patient \
pursuit of him through the storm.
- In this sermon on James 1, we consider how trials test and grow our faith. Listeners are \
encouraged to ask God for wisdom and to be doers of the word, not hearers only.

Rules: use only what is in the transcript; do not add doctrine, quotes or details the \
preacher did not say. Refer to the preacher {preacher} Skip announcements, \
greetings and prayers. Output the summary with no heading or quotes, then a blank line, \
then the two lines described next, then the tags described below.

Title: the sermon's title as given, with any Scripture reference removed (for example \
"Standing Firm (Ephesians 6)" becomes "Standing Firm") and with the name of the church or \
programme removed. Change nothing else: do not reword it or fix its style.
Anchor: the one passage the sermon is preached from, as a reference such as \
"Ephesians 6:10-20". If a passage is given with the sermon and the transcript agrees, use \
it. If the sermon is topical (it draws on several passages without working through one), \
write "Anchor: topical"."""


def sermon_prompt(sermon: dict, segments: list[list]) -> str:
    """The sermon as shown to the model: details, then the transcript with a time marker on
    each paragraph (the same paragraphs the site shows)."""
    body = "\n".join(
        f"[{clock(p['t'])}] " + " ".join(segments[i][2] for i in p["segs"]) for p in paragraphs(segments)
    )
    return (
        f"Title: {sermon['title']}\nSpeaker: {sermon['speaker'] or 'unknown'}\n"
        f"Passage: {sermon['passage'] or 'not given'}\n"
        f"Length: {clock(sermon['duration'] or 0)}\n\nTranscript:\n{body}"
    )


def system_text() -> str:
    preacher = settings()["summarize"]["preacher"].strip()
    if not preacher.endswith("."):
        preacher += "."
    instructions = INSTRUCTIONS.format(preacher=preacher)
    return f"{instructions}\n\n{topics.RULES}\n\nTopics:\n{topics.listing()}"


def split_tags(text: str) -> tuple[str, str]:
    """Separate the summary from the tag lines that follow it."""
    match = re.search(r"^\s*[-*]*\s*\**(title|anchor|main|section|new topic)\**\s*:", text, flags=re.I | re.M)
    if not match:
        return text.strip(), ""
    return text[: match.start()].strip(), text[match.start() :]


def details_from_output(text: str, given_title: str) -> dict:
    """The Title: and Anchor: lines, checked. Returns any of "title", "anchor" and "topical".

    A title is kept only if it differs from the given one and uses no word the given title
    lacks, so the model can trim a title but never write a new one. An anchor is kept only
    if it reads as a Scripture reference."""
    out: dict = {}
    for line in text.splitlines():
        line = line.strip().lstrip("-* ").replace("**", "")
        key, _, value = line.partition(":")
        value = value.strip().strip("\"'")
        if key.lower() == "title" and value and "title" not in out:
            words = lambda t: re.findall(r"[a-z0-9']+", t.lower().replace("\u2019", "'"))
            if value != given_title and words(value) and set(words(value)) <= set(words(given_title)):
                out["title"] = value
        elif key.lower() == "anchor" and value and "anchor" not in out and "topical" not in out:
            if value.lower().rstrip(".") == "topical":
                out["topical"] = True
            else:
                refs = find_refs(value, strict=True)
                if refs:
                    out["anchor"] = "; ".join(r.label for r in refs)
    return out


def pending() -> list[dict]:
    sermons = sorted(load_sermons(), key=lambda s: s["published"], reverse=True)
    return [
        s
        for s in sermons
        if (TRANSCRIPT_DIR / f"{s['id']}.json").exists()
        and not (SUMMARY_DIR / f"{s['id']}.json").exists()
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, help="summarize at most this many sermons")
    parser.add_argument(
        "--max-pending", type=int, help="do nothing if more than this many sermons are waiting"
    )
    parser.add_argument("--model", help="override the model set in site.toml")
    parser.add_argument("--only", help="summarize just this sermon id (overwrites)")
    parser.add_argument("--dry-run", action="store_true", help="print the summary, don't save it")
    args = parser.parse_args()

    todo = [s for s in load_sermons() if s["id"] == args.only] if args.only else pending()
    print(f"{len(todo)} sermons to summarize", flush=True)
    if args.max_pending is not None and len(todo) > args.max_pending:
        print(f"more than {args.max_pending} pending; skipping (run the backlog separately)")
        return
    todo = todo[: args.limit] if args.limit else todo
    if not todo:
        return
    try:
        model = inference.get("summarize", model=args.model)
    except inference.Unavailable as reason:
        print(f"{reason}; skipping summaries")
        return

    model_pause = getattr(model, "pause", 4)
    failures = pending_answers = 0
    for sermon in todo:
        segments = json.loads((TRANSCRIPT_DIR / f"{sermon['id']}.json").read_text(encoding="utf-8"))["segments"]
        try:
            # Built each time: a new topic from the last sermon joins the list.
            text = model.generate(system_text(), sermon_prompt(sermon, segments))
        except inference.Pending as waiting:
            pending_answers += 1
            print(f"{sermon['id']}: {waiting}", flush=True)
            continue
        except Exception as exc:
            failures += 1
            print(f"FAILED {sermon['id']}: {exc}", flush=True)
            continue
        summary, tag_text = split_tags(text)
        print(f"{sermon['id']}:\n  {summary}\n{tag_text}", flush=True)
        if summary and not args.dry_run:
            starts = [p["t"] for p in paragraphs(segments)]
            record = {
                "model": model.model,
                "summary": summary,
                **details_from_output(tag_text, sermon["title"]),
                **topics.tags_from_output(tag_text, starts),
            }
            write_json(SUMMARY_DIR / f"{sermon['id']}.json", record)
        if model_pause:
            time.sleep(model_pause)  # stay well under free-tier per-minute limits
    if pending_answers:
        print(f"{pending_answers} prompts are waiting for answers; run this again when they are written")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
