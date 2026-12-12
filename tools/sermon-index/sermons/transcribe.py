"""Transcribe sermons that don't have a transcript yet.

The provider and model are set in church.toml ([transcription]). Whisper uses the GPU when
CUDA is available (install with `uv sync --extra gpu`), otherwise falls back to CPU. Safe
to interrupt and re-run: each transcript is written atomically as soon as it finishes.

The source ([source] in church.toml) fetches the audio. If it can't (for YouTube, a blocked or
failed download), the sermon is reported and left for the next run, and the others go on.
"""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
import time
from pathlib import Path

from . import TRANSCRIPT_DIR, sources, transcription
from .sync import load_sermons, write_json


def _reason(exc: BaseException) -> str:
    """One line about why something failed."""
    text = str(exc).strip()
    return text.splitlines()[0].removeprefix("ERROR: ") if text else repr(exc)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, help="transcribe at most this many sermons")
    parser.add_argument(
        "--max-pending",
        type=int,
        help="do nothing if more than this many sermons are waiting (keeps CI from "
        "attempting a backlog that should be run on a GPU)",
    )
    parser.add_argument("--model", help="override the model set in church.toml")
    parser.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"], help="Whisper only")
    parser.add_argument("--batch-size", type=int, help="Whisper only")
    parser.add_argument("--only", help="transcribe just this sermon id (overwrites)")
    parser.add_argument(
        "--oldest-first",
        action="store_true",
        help="work from the oldest sermon forward (lets a second machine take the other end)",
    )
    args = parser.parse_args()

    sermons = sorted(load_sermons(), key=lambda s: s["published"], reverse=not args.oldest_first)
    if args.only:
        pending = [s for s in sermons if s["id"] == args.only]
    else:
        pending = [s for s in sermons if not (TRANSCRIPT_DIR / f"{s['id']}.json").exists()]
    print(f"{len(pending)} of {len(sermons)} sermons need transcripts", flush=True)
    if args.max_pending is not None and len(pending) > args.max_pending:
        print(f"more than {args.max_pending} pending; skipping (run the backlog locally)")
        return
    pending = pending[: args.limit] if args.limit else pending
    if not pending:
        return

    source = sources.get()
    transcriber = transcription.get(model=args.model, device=args.device, batch_size=args.batch_size)
    failures = unfetched = 0
    total_audio = total_wall = 0.0
    with tempfile.TemporaryDirectory() as tmp:
        for i, sermon in enumerate(pending, 1):
            folder = Path(tmp) / sermon["id"]
            folder.mkdir()
            started = time.time()
            try:
                audio = source.fetch_audio(sermon, folder)
            except Exception as exc:  # blocked or failed download; a re-run retries it
                unfetched += 1
                print(
                    f"[{i}/{len(pending)}] could not fetch audio for {sermon['id']}: "
                    f"{_reason(exc)}. Left for the next run.",
                    flush=True,
                )
                shutil.rmtree(folder, ignore_errors=True)
                continue
            try:
                result = transcriber.transcribe(audio)
            except Exception as exc:  # keep going; a re-run retries failures
                failures += 1
                print(f"[{i}/{len(pending)}] FAILED {sermon['id']}: {exc!r}", flush=True)
                continue
            finally:
                shutil.rmtree(folder, ignore_errors=True)
            write_json(TRANSCRIPT_DIR / f"{sermon['id']}.json", {"model": transcriber.model, **result})
            wall = max(time.time() - started, 0.001)  # a clock tick can read as zero
            total_audio, total_wall = total_audio + result["duration"], total_wall + wall
            print(
                f"[{i}/{len(pending)}] {sermon['id']}: {result['duration'] / 60:.0f} min audio "
                f"in {wall:.0f}s ({result['duration'] / wall:.0f}x), "
                f"{len(result['segments'])} segments",
                flush=True,
            )
    if total_wall:
        print(f"done: {total_audio / 3600:.1f} h audio in {total_wall / 60:.1f} min, {failures} failed")
    if unfetched:
        print(f"{unfetched} could not be fetched; they are still pending")
    sys.exit(1 if failures or unfetched else 0)


if __name__ == "__main__":
    main()
