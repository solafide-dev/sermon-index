"""A YouTube playlist as a sermon source, read with yt-dlp.

Sync lists the playlist (one cheap request), then asks for the details of each video that has
no record yet, with a short pause between requests. Videos that are private, deleted,
members-only, upcoming or still live are skipped and tried again on the next run.

YouTube blocks per-video requests from datacenter addresses such as GitHub Actions: listing
the playlist works there, but video details and audio downloads do not. Run sync and
transcribe for a YouTube source on a home connection (or, later, through a Tailscale exit
node). yt-dlp needs a JavaScript runtime for YouTube; deno is installed with the project.
"""

from __future__ import annotations

import re
import sys
import time
from collections import Counter
from datetime import datetime, timezone as dt_timezone
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from zoneinfo import ZoneInfo

from ..bible import find_refs
from ..sync import parse_description

PAUSE = 2.0  # seconds between per-video requests
_PLAYLIST_ID = re.compile(r"^[A-Za-z0-9_-]{10,}$")
_GONE_TITLES = {"[Private video]", "[Deleted video]", "[Unavailable video]"}


def playlist_id(value: str) -> str:
    """The id from a playlist id or a playlist URL, or "" if it is neither."""
    value = (value or "").strip()
    if "/" in value or "list=" in value:
        url = value if "://" in value else f"https://{value}"
        value = parse_qs(urlparse(url).query).get("list", [""])[0]
    return value if _PLAYLIST_ID.match(value) else ""


def watch_url(video_id: str) -> str:
    return f"https://www.youtube.com/watch?v={video_id}"


def skip_reason(info: dict) -> str:
    """Why a video (a playlist entry or its full details) can't be used yet, or "" if it can."""
    if not info.get("title") or info["title"] in _GONE_TITLES:
        return "unavailable"
    availability = info.get("availability")
    if availability == "private":
        return "private"
    if availability in ("premium_only", "subscriber_only"):
        return "members-only"
    if availability == "needs_auth":
        return "sign-in required"
    live = info.get("live_status")
    if live == "is_upcoming":
        return "upcoming"
    if live in ("is_live", "post_live"):
        return "live"
    return ""


def error_reason(message: str) -> str:
    """Sort a yt-dlp error into a skip reason. "blocked" means YouTube refused this address
    (a bot check or rate limit), so asking about more videos now is pointless."""
    m = message.lower()
    if "not a bot" in m or "sign in to confirm" in m or "try again later" in m or "429" in m:
        return "blocked"
    if "member" in m:
        return "members-only"
    if "private" in m:
        return "private"
    if "premiere" in m or "live event" in m or "will begin" in m or "scheduled" in m:
        return "upcoming"
    if "unavailable" in m or "removed" in m or "terminated" in m or "deleted" in m:
        return "unavailable"
    return "error"


def first_line(exc: BaseException) -> str:
    text = str(exc).strip()
    return text.splitlines()[0].removeprefix("ERROR: ") if text else repr(exc)


def record(info: dict, timezone: str, speaker: str = "") -> dict:
    """A sermon record from yt-dlp's details for one video. Same keys as the RSS source,
    plus youtube_id."""
    video_id = info["id"]
    title = info["title"].strip()
    stamp = info.get("release_timestamp") or info.get("timestamp")
    tz = ZoneInfo(timezone)
    if stamp:
        published = datetime.fromtimestamp(stamp, dt_timezone.utc)
        day = published.astimezone(tz).date()
    else:  # only a date (YYYYMMDD); take it as midnight in the church's time zone
        day = datetime.strptime(info["upload_date"], "%Y%m%d").date()
        published = datetime(day.year, day.month, day.day, tzinfo=tz).astimezone(dt_timezone.utc)
    described = parse_description(info.get("description") or "")
    passage = "; ".join(r.label for r in find_refs(title, strict=True)) or described["passage"]
    return {
        "guid": video_id,
        "title": title,
        "date": day.isoformat(),
        "published": published.isoformat(),
        "speaker": described["speaker"] or speaker,
        "passage": passage,
        # A YouTube description is not a sermon summary (links, chapters, promotion), so it
        # is not kept. Summaries come from the transcript.
        "summary": "",
        "duration": int(info.get("duration") or 0),
        "audio_url": "",
        "audio_bytes": 0,
        "link": watch_url(video_id),
        "image": f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
        "youtube_id": video_id,
    }


class _Log:
    """yt-dlp's messages: warnings are shown, errors are raised and reported by the caller."""

    def debug(self, msg: str) -> None:
        pass

    info = debug
    error = debug

    def warning(self, msg: str) -> None:
        print(f"yt-dlp: {msg.removeprefix('WARNING: ')}", file=sys.stderr, flush=True)


class YouTubeSource:
    def __init__(self, playlist: str, timezone: str, speaker: str = "", pause: float = PAUSE):
        self.playlist = playlist
        self.timezone = timezone
        self.speaker = speaker
        self.pause = pause

    def _ydl(self, **options):
        import yt_dlp

        return yt_dlp.YoutubeDL({"quiet": True, "noprogress": True, "logger": _Log(), **options})

    def listing(self) -> list[dict]:
        """The playlist's entries, without per-video requests."""
        with self._ydl(extract_flat="in_playlist") as ydl:
            info = ydl.extract_info(f"https://www.youtube.com/playlist?list={self.playlist}", download=False)
        return [e for e in info.get("entries") or [] if e and e.get("id")]

    def details(self, video_id: str) -> dict:
        with self._ydl(skip_download=True) as ydl:
            return ydl.extract_info(watch_url(video_id), download=False)

    def episodes(self, known: dict[str, dict] | None = None, limit: int | None = None) -> list[dict]:
        """Records for the playlist. Videos already in `known` (guid -> record) are returned
        as they are, with no request; only new videos are looked up, and at most `limit`
        of those, in playlist order."""
        from yt_dlp.utils import DownloadError

        known = known or {}
        entries = self.listing()
        out, todo, skipped = [], [], Counter()
        for entry in entries:
            if entry["id"] in known:
                out.append({k: v for k, v in known[entry["id"]].items() if k != "id"})
            elif reason := skip_reason(entry):
                skipped[reason] += 1
            else:
                todo.append(entry["id"])
        held = max(len(todo) - limit, 0) if limit is not None else 0
        todo = todo[: len(todo) - held]
        new = left = 0
        for n, video_id in enumerate(todo):
            if n:
                time.sleep(self.pause)
            try:
                info = self.details(video_id)
            except DownloadError as exc:
                if error_reason(str(exc)) == "blocked":
                    left = len(todo) - n
                    print(
                        f"youtube: stopped: YouTube refused a request ({first_line(exc)}). "
                        f"{left} new videos left for the next run. This needs a home connection.",
                        flush=True,
                    )
                    break
                skipped[error_reason(str(exc))] += 1
                continue
            if reason := skip_reason(info):
                skipped[reason] += 1
                continue
            out.append(record(info, self.timezone, self.speaker))
            new += 1
        why = ", ".join(f"{count} {reason}" for reason, count in skipped.most_common())
        print(
            f"youtube: {len(entries)} in playlist: {len(out) - new} known, {new} new, "
            f"{sum(skipped.values())} skipped{f' ({why})' if why else ''}"
            f"{f', {left} not fetched yet' if left else ''}"
            f"{f', {held} left for later (--limit)' if held else ''}",
            flush=True,
        )
        return out

    def fetch_audio(self, record: dict, dest: Path) -> Path:
        """Download the video's best audio-only stream into dest."""
        video_id = record.get("youtube_id") or record["guid"]
        options = {"format": "bestaudio/best", "outtmpl": str(dest / "audio.%(ext)s"), "retries": 3}
        with self._ydl(**options) as ydl:
            info = ydl.extract_info(watch_url(video_id), download=True)
            downloads = info.get("requested_downloads") or [{}]
            return Path(downloads[0].get("filepath") or ydl.prepare_filename(info))


def create(settings: dict) -> YouTubeSource:
    source = settings["source"]
    return YouTubeSource(playlist_id(source["playlist"]), settings["church"]["timezone"], source["speaker"])
