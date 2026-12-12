"""Language models. `[inference]` in church.toml picks a provider and model, with optional
overrides per task (`[inference.tasks.<task>]`).

A provider is an object with a `model` attribute (the name saved with the result) and one
method, `generate(system, prompt, image=None)`, which returns the model's text reply.
`system` holds the instructions and `prompt` the material to work on. `image`, when given,
is one picture to look at as well, as a `(mime type, bytes)` pair.

To add a provider, write a module here with a `create(model)` function and add it to
PROVIDERS. `create` should raise `Unavailable` with a short reason when the provider can't
run (for example, no API key), so a scheduled run can skip the task without failing.
"""

from __future__ import annotations

import importlib
from typing import Protocol

# Name in church.toml -> module that provides it.
PROVIDERS = {"gemini": "sermons.inference.gemini", "agent": "sermons.inference.agent"}


class Unavailable(Exception):
    """The provider can't run here, for example because its API key is not set."""


class Pending(Exception):
    """The answer is not ready yet (the agent provider is waiting for it). Not a failure:
    run the task again later."""


class Provider(Protocol):
    model: str

    def generate(self, system: str, prompt: str, image: tuple[str, bytes] | None = None) -> str: ...


def get(task: str, model: str | None = None, settings: dict | None = None) -> Provider:
    """The provider for a task. `model` overrides the one in church.toml."""
    from ..config import ConfigError, inference_for, settings as load_settings

    chosen = inference_for(task, settings or load_settings())
    name = chosen["provider"]
    if name not in PROVIDERS:
        raise ConfigError(f"unknown inference provider {name!r}. Known: {', '.join(sorted(PROVIDERS))}.")
    return importlib.import_module(PROVIDERS[name]).create(model or chosen["model"])
