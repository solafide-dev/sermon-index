"""A podcast RSS feed as a sermon source."""

from __future__ import annotations

import time
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from ..sync import parse_description

ITUNES = "{http://www.itunes.com/dtds/podcast-1.0.dtd}"


def _duration(value: str | None) -> int:
    if not value:
        return 0
    seconds = 0
    for part in value.split(":"):
        seconds = seconds * 60 + int(float(part))
    return seconds


def fetch_feed(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "sermon-archive/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def download(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "sermon-archive/1.0"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=120) as resp, open(dest, "wb") as out:
                while chunk := resp.read(1 << 20):
                    out.write(chunk)
            return
        except OSError:
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))


def parse_feed(xml: bytes, timezone: str) -> list[dict]:
    channel = ET.fromstring(xml).find("channel")
    tz = ZoneInfo(timezone)
    episodes = []
    for item in channel.iter("item"):
        enclosure = item.find("enclosure")
        if enclosure is None:
            continue
        published = parsedate_to_datetime(item.findtext("pubDate"))
        image = item.find(f"{ITUNES}image")
        episodes.append(
            {
                "guid": item.findtext("guid").strip(),
                "title": item.findtext("title").strip(),
                "date": published.astimezone(tz).date().isoformat(),
                "published": published.isoformat(),
                **parse_description(item.findtext("description") or ""),
                "duration": _duration(item.findtext(f"{ITUNES}duration")),
                "audio_url": enclosure.get("url"),
                "audio_bytes": int(enclosure.get("length") or 0),
                "link": (item.findtext("link") or "").strip(),
                "image": image.get("href") if image is not None else "",
            }
        )
    return episodes


class RssSource:
    def __init__(self, feed_url: str, timezone: str):
        self.feed_url = feed_url
        self.timezone = timezone

    def episodes(self, known: dict[str, dict] | None = None, limit: int | None = None) -> list[dict]:
        episodes = parse_feed(fetch_feed(self.feed_url), self.timezone)
        if limit is None:
            return episodes
        # Keep what is already recorded, and only the newest `limit` of the rest.
        known = known or {}
        new = sorted((e for e in episodes if e["guid"] not in known), key=lambda e: e["published"], reverse=True)
        keep = {e["guid"] for e in new[:limit]}
        return [e for e in episodes if e["guid"] in known or e["guid"] in keep]

    def fetch_audio(self, record: dict, dest: Path) -> Path:
        path = dest / "audio.mp3"
        download(record["audio_url"], path)
        return path


def create(settings: dict) -> RssSource:
    return RssSource(settings["source"]["feed_url"], settings["church"]["timezone"])
