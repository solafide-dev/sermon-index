"""Write a short summary for each transcribed sermon that doesn't have one yet.

Summaries are stored in data/summaries/<id>.json and replace any summary from the feed.
The language model is set in church.toml ([inference]; this is the "summarize" task). The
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
"Standing Firm (Ephesians 6)" becomes "Standing Firm") and with any date and the name of \
the church, service or programme removed. If that would leave nothing, keep the Scripture \
reference as the title (for example "Sunday Service - Nahum - July 5" becomes "Nahum"). \
Change nothing else: do not reword it or fix its style.{picture}
Anchor: the one passage the sermon is preached from, as a reference such as \
"Ephesians 6:10-20". If a passage is given with the sermon and the transcript agrees, use \
it. If the sermon is topical (it draws on several passages without working through one), \
write "Anchor: topical"."""


PICTURE = """
Picture title: a picture made for this sermon is attached. If it shows the sermon's own \
title, write that title here exactly as it is worded in the picture, in ordinary title \
capitals if the picture is all capitals. Leave out any Scripture reference, date, church \
name, and a series name shown as well as the sermon's title. If the picture shows only a \
series name, a Bible book, or no title at all, write "Picture title: none". Never write a \
title that is not in the picture."""


BOUNDS = """
Sermon: this recording is a whole service. Give the time markers where the sermon itself \
starts and where it stops, copied from the transcript, as "Sermon: 28:04 | 1:12:53". Start \
at the Scripture reading when it leads straight into the sermon, otherwise where the \
preacher begins. Include the preacher's own closing prayer. The second marker is the first \
paragraph after the sermon (a closing song, communion, the offering, announcements, a \
benediction by someone else); write "end" if the sermon runs to the end of the recording. \
Leave out the songs, welcome, announcements and prayers before it. Summarize and tag only \
the sermon."""


def sermon_bounds(text: str, starts: list[int], duration: float) -> dict | None:
    """The Sermon: line as {"start", "end"} in seconds, or None. Both times must be paragraph
    markers that were shown (or "end"), and the sermon at least five minutes long."""
    from .topics import _seconds

    for line in text.splitlines():
        line = line.strip().lstrip("-* ").replace("**", "")
        if not line.lower().startswith("sermon:"):
            continue
        parts = [p.strip() for p in line[7:].split("|")]
        if len(parts) != 2:
            return None
        start = _seconds(parts[0])
        end = int(duration) if parts[1].lower().strip(" .[]") == "end" else _seconds(parts[1])
        ok_end = end in starts or parts[1].lower().strip(" .[]") == "end"
        if start in starts and ok_end and end - start >= 300:
            return {"start": start, "end": end}
        return None
    return None


def picture(sermon: dict) -> tuple[str, bytes] | None:
    """The sermon's picture for the model to read a title from, or None when the church has
    not asked for that or it can't be fetched."""
    import urllib.request

    if settings()["summarize"]["title_from"] != "image":
        return None
    urls = [sermon.get("image") or ""]
    if sermon.get("youtube_id"):  # the large thumbnail reads better, where a video has one
        urls.insert(0, f"https://i.ytimg.com/vi/{sermon['youtube_id']}/maxresdefault.jpg")
    for url in filter(None, urls):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(request, timeout=30) as resp:
                mime = resp.headers.get_content_type()
                data = resp.read(8_000_000)
            if mime in ("image/jpeg", "image/png", "image/webp"):
                return mime, data
        except OSError:
            continue
    print(f"{sermon['id']}: no picture could be fetched; using the title as given", flush=True)
    return None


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


def system_text(with_picture: bool = False) -> str:
    """The instructions. Finding the sermon inside a whole service is added when the church
    has turned that on."""
    preacher = settings()["summarize"]["preacher"].strip()
    if not preacher.endswith("."):
        preacher += "."
    instructions = INSTRUCTIONS.format(preacher=preacher, picture=PICTURE if with_picture else "")
    bounds = BOUNDS if settings()["features"]["sermon_only"] else ""
    return f"{instructions}{bounds}\n\n{topics.RULES}\n\nTopics:\n{topics.listing()}"


def split_tags(text: str) -> tuple[str, str]:
    """Separate the summary from the tag lines that follow it."""
    match = re.search(r"^\s*[-*]*\s*\**(title|picture title|anchor|sermon|main|section|new topic)\**\s*:", text, flags=re.I | re.M)
    if not match:
        return text.strip(), ""
    return text[: match.start()].strip(), text[match.start() :]


def details_from_output(text: str, given_title: str, with_picture: bool = False) -> dict:
    """The Title:, Picture title: and Anchor: lines, checked. Returns any of "title",
    "title_from", "anchor" and "topical".

    A title read from the sermon's picture (only when one was shown) replaces the given one.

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
        elif key.lower() == "picture title" and with_picture and "picture" not in out:
            if value.lower().rstrip(".") != "none" and len(value) <= 100 and re.search(r"[A-Za-z]", value):
                out["picture"] = value
        elif key.lower() == "anchor" and value and "anchor" not in out and "topical" not in out:
            if value.lower().rstrip(".") == "topical":
                out["topical"] = True
            else:
                refs = find_refs(value, strict=True)
                if refs:
                    out["anchor"] = "; ".join(r.label for r in refs)
    if "picture" in out:
        out["title"], out["title_from"] = out.pop("picture"), "image"
    return out


def found_bounds(tag_text: str, starts: list[int], sermon: dict) -> dict | None:
    if not settings()["features"]["sermon_only"]:
        return None
    return sermon_bounds(tag_text, starts, sermon["duration"] or 0)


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
    parser.add_argument("--model", help="override the model set in church.toml")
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
            image = picture(sermon)
            text = model.generate(system_text(bool(image)), sermon_prompt(sermon, segments), image)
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
                **details_from_output(tag_text, sermon["title"], bool(image)),
                **({"sermon": bounds} if (bounds := found_bounds(tag_text, starts, sermon)) else {}),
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
