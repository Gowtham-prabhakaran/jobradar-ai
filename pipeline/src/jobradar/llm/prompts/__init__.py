"""Versioned prompt files: ``<name>.v<N>.md``. The highest N is used; ``prompt_version`` is the
file stem (e.g. ``rerank.v1``) and is stored with every LLM output. Bump N when changing a prompt.

Placeholders use ``$name`` (``string.Template``) so JSON braces in prompts need no escaping.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from string import Template

PROMPTS_DIR = Path(__file__).parent
_VERSION = re.compile(r"\.v(\d+)$")


@dataclass(frozen=True)
class Prompt:
    version: str
    template: str

    def render(self, **values: str) -> str:
        """Fill every ``$placeholder``; a missing value raises ``KeyError``."""
        return Template(self.template).substitute(values)


def load_prompt(name: str, directory: Path = PROMPTS_DIR) -> Prompt:
    candidates = []
    for path in directory.glob(f"{name}.v*.md"):
        match = _VERSION.search(path.stem)
        if match and path.stem == f"{name}.v{match.group(1)}":
            candidates.append((int(match.group(1)), path))
    if not candidates:
        raise FileNotFoundError(f"No prompt file {name}.v<N>.md in {directory}")
    _, path = max(candidates)
    return Prompt(version=path.stem, template=path.read_text(encoding="utf-8"))
