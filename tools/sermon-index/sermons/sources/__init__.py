"""Where sermons come from. `[source] type` in church.toml picks one.

A source has two methods.

`episodes(known)` returns a list of dicts, one per sermon, with these keys (sync adds the id
and writes each to data/sermons/<id>.json):

    guid, title, date (YYYY-MM-DD in the church's time zone), published (ISO 8601),
    speaker, passage, summary, duration (seconds), audio_url, audio_bytes, link, image

A source may add keys of its own (YouTube adds youtube_id). `known` maps the guid of each
sermon already on disk to its record, so a source that pays per request (YouTube) can look
up only new ones; a source may ignore it.

`fetch_audio(record, dest)` downloads a sermon's audio into the folder `dest` and returns
the file's path. It raises an exception if the audio can't be fetched; transcribe reports
it and leaves the sermon for the next run.

To add a source, write a module here with a `create(settings)` function that returns such
an object, and add it to PROVIDERS.
"""

from __future__ import annotations

import importlib
from pathlib import Path
from typing import Protocol

# Name in church.toml -> module that provides it.
PROVIDERS = {"rss": "sermons.sources.rss", "youtube": "sermons.sources.youtube"}


class Source(Protocol):
    def episodes(self, known: dict[str, dict] | None = None, limit: int | None = None) -> list[dict]: ...

    def fetch_audio(self, record: dict, dest: Path) -> Path: ...


def get(settings: dict | None = None) -> Source:
    from ..config import ConfigError, settings as load_settings

    settings = settings or load_settings()
    name = settings["source"]["type"]
    if name not in PROVIDERS:
        raise ConfigError(f"unknown source provider {name!r}. Known: {', '.join(sorted(PROVIDERS))}.")
    return importlib.import_module(PROVIDERS[name]).create(settings)
