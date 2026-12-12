"""Read the church's settings from church.toml (at the top of the church's repo, or in
SERMONS_HOME if set).

Everything that differs from one church to another lives in that file. Code asks for it with
`settings()`, which reads the file once and checks it. Paths stay in `sermons/__init__.py`.

`python -m sermons.config weekly.run_by` prints one setting, for the workflow to read.
"""

from __future__ import annotations

import copy
import importlib
import os
import tomllib
from functools import lru_cache
from pathlib import Path

from . import ROOT, TOOL

CHURCH_TOML = ROOT / "church.toml"
SCHEMA = 1


class ConfigError(SystemExit):
    """A problem with church.toml. It is a SystemExit so a command prints the message and
    stops, without a traceback."""

    def __init__(self, message: str):
        super().__init__(f"church.toml: {message}")


# Keys a church must set. Everything else has a default below.
REQUIRED = [
    "church.name",
    "church.timezone",
    "site.title",
    "site.url",
    "source.type",
]

DEFAULTS = {
    "church": {"location": "", "url": ""},
    "weekly": {"run_by": "actions"},
    "site": {"credit": True},
    "branding": {
        "wordmark_bold": "",
        "wordmark_plain": "",
        "assets": "",
        "logo": "",
        "theme": "classic",
        "stylesheet": "",
        "templates": "",
        "style": {"sermon_list": "rows"},
        "colors": {"dark": {}},
        "fonts": {"stylesheet": ""},
    },
    # listen_label and listen_url default to the YouTube playlist for type = "youtube".
    "source": {"listen_label": "", "listen_url": "", "speaker": ""},
    "bible": {
        "display": "bsb",
        "display_name": "Berean Standard Bible",
        "display_abbreviation": "BSB",
        "display_url": "https://berean.bible",
        "display_license": "public domain",
        "match": ["bsb", "kjv", "asv"],
        "link": {"label": "", "url": "", "note": ""},
    },
    "transcription": {"provider": "whisper", "model": "large-v3-turbo", "hint": ""},
    "inference": {"provider": "gemini", "model": "gemini-4-hydrogen", "tasks": {}},
    "summarize": {
        "preacher": "by first name only, and never use a title such as Pastor, Elder, Brother or Dr.",
        "title_from": "details",
    },
    "features": {"sermon_only": False},
}

# Inference tasks that can have their own provider and model.
TASKS = ("summarize",)
TITLE_SOURCES = ("details", "image")
# Who does the weekly work: GitHub Actions, or an agent (or person) who pushes the results.
RUNNERS = ("actions", "agent")


def _merge(defaults: dict, given: dict) -> dict:
    out = copy.deepcopy(defaults)
    for key, value in given.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


def _lookup(data: dict, dotted: str):
    node = data
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def _check_provider(kind: str, name: str, package: str) -> None:
    known = importlib.import_module(package).PROVIDERS
    if name not in known:
        raise ConfigError(f"unknown {kind} provider {name!r}. Known: {', '.join(sorted(known))}.")


def load(path: Path | str = CHURCH_TOML) -> dict:
    """Read and check a settings file. Raises ConfigError with a plain message on a problem."""
    path = Path(path)
    if not path.exists():
        if (path.parent / "site.toml").exists():
            raise ConfigError(f"{path} not found. The settings file is now called church.toml: rename site.toml.")
        raise ConfigError(
            f"{path} not found. Copy church.toml from the starter repo "
            "and fill in your church's details."
        )
    try:
        given = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as err:
        raise ConfigError(f"{path.name} is not valid TOML: {err}") from None

    schema = given.get("schema")
    if schema is None:
        raise ConfigError("missing 'schema = 1' at the top of the file.")
    if schema != SCHEMA:
        raise ConfigError(f"schema {schema} is not supported; this version reads schema {SCHEMA}.")

    from .themes import LENGTHS, SERMON_LISTS, STYLE, THEMES

    theme = given.get("branding", {}).get("theme", "classic")
    if theme not in THEMES:
        raise ConfigError(f"unknown [branding] theme {theme!r}. Known: {', '.join(THEMES)}.")
    cfg = _merge(_merge(DEFAULTS, {"branding": THEMES[theme]}), given)
    for key, value in cfg["branding"]["style"].items():
        choices = SERMON_LISTS if key == "sermon_list" else STYLE.get(key)
        if choices is None and key not in LENGTHS:
            known = ", ".join(sorted([*STYLE, *LENGTHS, "sermon_list"]))
            raise ConfigError(f"unknown key '{key}' in [branding.style]. Known: {known}.")
        if choices is not None and value not in choices:
            raise ConfigError(f"[branding.style] {key} = {value!r} is not one of: {', '.join(choices)}.")
    for key in REQUIRED:
        value = _lookup(cfg, key)
        if value is None or value == "":
            section, _, name = key.rpartition(".")
            raise ConfigError(f"missing required key '{name}' in [{section}].")

    _check_provider("source", cfg["source"]["type"], "sermons.sources")
    if cfg["source"]["type"] == "rss" and not cfg["source"].get("feed_url"):
        raise ConfigError("missing required key 'feed_url' in [source] (needed for type = \"rss\").")
    if cfg["source"]["type"] == "youtube":
        _check_youtube(cfg["source"], given.get("source", {}))
    _check_provider("transcription", cfg["transcription"]["provider"], "sermons.transcription")
    _check_provider("inference", cfg["inference"]["provider"], "sermons.inference")
    for task, override in cfg["inference"]["tasks"].items():
        if task not in TASKS:
            raise ConfigError(f"unknown inference task {task!r} in [inference.tasks]. Known: {', '.join(TASKS)}.")
        if "provider" in override:
            _check_provider("inference", override["provider"], "sermons.inference")
    if cfg["weekly"]["run_by"] not in RUNNERS:
        raise ConfigError(f"[weekly] run_by is {cfg['weekly']['run_by']!r}. Known: {', '.join(RUNNERS)}.")
    if cfg["summarize"]["title_from"] not in TITLE_SOURCES:
        raise ConfigError(
            f"[summarize] title_from is {cfg['summarize']['title_from']!r}. Known: {', '.join(TITLE_SOURCES)}."
        )
    if not cfg["bible"]["match"]:
        raise ConfigError("[bible] match needs at least one translation.")
    return cfg


def _check_youtube(source: dict, given: dict) -> None:
    """Check the playlist and fill in the "listen on" link, unless the file sets it."""
    from .sources.youtube import playlist_id

    if not source.get("playlist"):
        raise ConfigError("missing required key 'playlist' in [source] (needed for type = \"youtube\").")
    pid = playlist_id(source["playlist"])
    if not pid:
        raise ConfigError(f"[source] playlist {source['playlist']!r} is not a YouTube playlist id or URL.")
    if "listen_label" not in given:
        source["listen_label"] = "YouTube"
    if "listen_url" not in given:
        source["listen_url"] = f"https://www.youtube.com/playlist?list={pid}"


@lru_cache(maxsize=1)
def settings() -> dict:
    """The settings from church.toml, read once per run."""
    return load()


def inference_for(task: str, cfg: dict | None = None) -> dict:
    """Provider and model for one inference task: the default, with any per-task override."""
    cfg = cfg or settings()
    base = {"provider": cfg["inference"]["provider"], "model": cfg["inference"]["model"]}
    override = cfg["inference"]["tasks"].get(task, {})
    if "provider" in override and "model" not in override and override["provider"] != base["provider"]:
        raise ConfigError(f"[inference.tasks.{task}] sets a provider, so it needs a model too.")
    return {**base, **override}


def secret(name: str) -> str:
    """A key from the environment, or from .env for local runs: the church folder's .env,
    then the .env of the repo this tool sits in, so one key serves every church tried with
    SERMONS_HOME."""
    value = os.environ.get(name, "")
    for env in (ROOT / ".env", TOOL.parent.parent / ".env"):
        if value or not env.exists():
            continue
        raw = env.read_bytes()
        # PowerShell's `echo ... > .env` writes UTF-16; accept either encoding.
        text = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig")
        for line in text.splitlines():
            key, _, found = line.partition("=")
            if key.strip() == name:
                value = found.strip().strip("\"'")
    return value


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: python -m sermons.config <section.key>, for example weekly.run_by")
    found = _lookup(settings(), sys.argv[1])
    if found is None:
        raise ConfigError(f"no setting named {sys.argv[1]!r}.")
    print(found)
