"""Matched, bounded decisions on new chapter variants. Importing is offline."""

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    """The controller can expose task and tools only. Keep checks local."""

    chapter: str
    index: int
    task: str
    tools: dict[str, str]
    recommended: str
    check: Callable[[str], bool]
    needs_review: bool = False
    baseline: str | None = None
