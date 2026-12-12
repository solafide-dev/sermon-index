"""Speech to text. `[transcription] provider` in church.toml picks one.

A provider is an object with a `model` attribute (the name saved with each transcript) and
one method, `transcribe(audio_path)`, which returns

    {"duration": seconds, "segments": [[start_seconds, end_seconds, text], ...]}

with segments about a sentence long.

To add a provider, write a module here with a
`create(settings, model, prompt, **options)` function and add it to PROVIDERS.
"""

from __future__ import annotations

import importlib
from pathlib import Path
from typing import Protocol

# Name in church.toml -> module that provides it.
PROVIDERS = {"whisper": "sermons.transcription.whisper"}


class Transcriber(Protocol):
    model: str

    def transcribe(self, audio: Path) -> dict: ...


def prompt(settings: dict) -> str:
    """A hint for the recogniser: the church, the town, and how Scripture is cited."""
    church = settings["church"]
    place = f" in {church['location']}" if church["location"] else ""
    text = (
        f"A sermon from {church['name']}{place}. Turn in your Bibles to "
        "Romans 8:28, 1 Corinthians 13:4-7, and Psalm 23."
    )
    hint = settings["transcription"]["hint"]
    return f"{text} {hint}" if hint else text


def get(settings: dict | None = None, model: str | None = None, **options) -> Transcriber:
    """The configured provider. `model` overrides the one in church.toml; `options` are
    provider-specific (Whisper takes device and batch_size)."""
    from ..config import ConfigError, settings as load_settings

    settings = settings or load_settings()
    name = settings["transcription"]["provider"]
    if name not in PROVIDERS:
        raise ConfigError(f"unknown transcription provider {name!r}. Known: {', '.join(sorted(PROVIDERS))}.")
    module = importlib.import_module(PROVIDERS[name])
    return module.create(settings, model or settings["transcription"]["model"], prompt(settings), **options)
