"""Sync episode metadata from the sermon source (see church.toml) into data/sermons/*.json."""

from __future__ import annotations

import argparse
import html
import json
import re
from datetime import datetime
from pathlib import Path

from . import DATA, SERMON_DIR, sources
from .bible import find_refs
from .config import settings

OVERRIDES = DATA / "overrides.json"
# Keys a publishing agent adds to a record, which no source returns. Sync keeps them.
KEPT = ("source_file", "published_to")
_SEPARATORS = re.compile(r"\s*(?:\s[-–—]\s|\|)\s*")


def _lines(description: str) -> list[str]:
    text = re.sub(r"</p\s*>|<br\s*/?>", "\n", description or "", flags=re.I)
    text = html.unescape(re.sub(r"<[^>]+>", "", text))
    return [ln.strip() for ln in text.splitlines() if ln.strip()]


def parse_description(description: str) -> dict:
    """Split a description like 'John Smith - Matthew 12:15-21' (+ optional summary)."""
    lines = _lines(description)
    header: list[str] = []
    while lines and len(header) < 2 and len(lines[0]) <= 80:
        header.append(lines.pop(0))
    head = " | ".join(header)
    refs = find_refs(head, strict=True)

    rest = head
    for ref in reversed(refs):
        rest = rest[: ref.start] + " | " + rest[ref.end :]
    speaker = ""
    for piece in _SEPARATORS.split(rest):
        piece = re.sub(r"^Pastor\s+", "", piece.strip(" -–—|:,"))
        if piece and len(piece.split()) <= 4 and piece[0].isupper() and not speaker:
            if not re.match(r"(?i)a look at", piece):
                speaker = piece
    return {
        "speaker": speaker,
        "passage": "; ".join(r.label for r in refs),
        "summary": " ".join(lines),
    }


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60].strip("-") or "sermon"


def load_sermons(include_hidden: bool = False) -> list[dict]:
    """Every sermon record. Ones marked "hidden" in overrides.json are left out of the site."""
    sermons = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(SERMON_DIR.glob("*.json"))]
    # [source] speaker in church.toml fills in for sermons whose own details name no one.
    default = settings()["source"]["speaker"]
    for s in sermons:
        if default and not s.get("speaker"):
            s["speaker"] = default
    return [s for s in sermons if include_hidden or not s.get("hidden")]


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tmp.replace(path)


def sync(episodes: list[dict]) -> tuple[int, int]:
    """Write new and changed episodes, as a source returns them, to data/sermons/."""
    existing = {s["guid"]: s for s in load_sermons(include_hidden=True)}
    used_ids = {s["id"] for s in existing.values()}
    overrides = json.loads(OVERRIDES.read_text(encoding="utf-8")) if OVERRIDES.exists() else {}
    added = updated = 0
    # Oldest first so id collisions resolve the same way on every run.
    for ep in sorted(episodes, key=lambda e: e["published"]):
        old = existing.get(ep["guid"])
        if old:
            ep["id"] = old["id"]
        else:
            base = f"{ep['date']}-{_slugify(ep['title'])}"
            ep["id"], n = base, 2
            while ep["id"] in used_ids:
                ep["id"], n = f"{base}-{n}", n + 1
            used_ids.add(ep["id"])
        ep.update({k: old[k] for k in KEPT if old and k in old and k not in ep})
        ep.update(overrides.get(ep["id"], {}))
        record = {"id": ep.pop("id"), **ep}
        if record != old:
            write_json(SERMON_DIR / f"{record['id']}.json", record)
            added, updated = added + (old is None), updated + (old is not None)
    return added, updated


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feed-file", help="read an RSS feed from a local file instead of the source")
    parser.add_argument(
        "--limit",
        type=int,
        help="add at most this many new sermons (the newest of a feed, the first of a playlist); "
        "a way to start with part of a large back catalogue",
    )
    args = parser.parse_args()
    if args.feed_file:
        from .sources.rss import parse_feed

        episodes = parse_feed(Path(args.feed_file).read_bytes(), settings()["church"]["timezone"])
    else:
        known = {s["guid"]: s for s in load_sermons(include_hidden=True)}
        episodes = sources.get().episodes(known, args.limit)
    added, updated = sync(episodes)
    print(f"{datetime.now():%H:%M:%S} sync: {added} new, {updated} updated, {len(load_sermons())} total")


if __name__ == "__main__":
    main()
