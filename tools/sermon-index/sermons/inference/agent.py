"""A coding agent (Claude Code or similar) as the language model, with no API key.

Useful for a backlog when someone already has an agent subscription. It works in two passes:

1. The task runs and finds no answers. Each prompt is written to
   `.agent/<name>.prompt.md` in the site folder, and the task reports it as waiting.
2. An agent reads each prompt file (and the picture beside it, `<name>.image.jpg`, when
   there is one) and writes its answer, and nothing else, to
   `.agent/<name>.response.md`.
3. The task runs again, reads the answers and finishes. Delete `.agent/` afterwards.

`model` in church.toml is only a label saved with the result, such as "claude-sonnet".
"""

from __future__ import annotations

import hashlib

from .. import ROOT
from . import Pending

FOLDER = ROOT / ".agent"


class Agent:
    pause = 0  # no rate limit to respect: answers are read from files

    def __init__(self, model: str):
        self.model = model

    def generate(self, system: str, prompt: str, image: tuple[str, bytes] | None = None) -> str:
        # Named by the prompt alone: the instructions can change between passes (the topic
        # list grows as sermons are tagged) without orphaning an answer.
        name = hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:16]
        response = FOLDER / f"{name}.response.md"
        if response.exists():
            text = response.read_text(encoding="utf-8").strip()
            if text:
                return text
        FOLDER.mkdir(parents=True, exist_ok=True)
        question = FOLDER / f"{name}.prompt.md"
        look = ""
        if image:
            mime, data = image
            picture = FOLDER / f"{name}.image.{mime.rpartition('/')[2].replace('jpeg', 'jpg')}"
            picture.write_bytes(data)
            look = f"The picture the instructions mention is the file {picture.name} next to this one. Look at it.\n\n"
        question.write_text(
            f"Write your answer, and nothing else, to the file {response.name} next to this one.\n\n{look}"
            f"# Instructions\n\n{system}\n\n# Material\n\n{prompt}\n",
            encoding="utf-8",
        )
        raise Pending(f"waiting for an agent to answer {question}")


def create(model: str) -> Agent:
    return Agent(model)
