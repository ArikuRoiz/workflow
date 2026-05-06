"""Domain types: the loaded `Workflow` and its `ValidationError`.

These live here rather than in loader.py so the dependency direction stays
clean: both loader (which builds them) and engine (which consumes them)
import from this module. Neither imports from the other.
"""
from dataclasses import dataclass

from .steps.base import Step


class ValidationError(Exception):
    """Raised when a workflow file is structurally invalid.

    Carries the full list of problems found, not just the first. A bad
    workflow should produce one error message that lists every issue, not
    a debugging-archaeology session of one-fix-at-a-time iteration.
    """

    def __init__(self, problems: list[str]):
        self.problems = list(problems)
        super().__init__(
            "workflow validation failed:\n  - " + "\n  - ".join(self.problems)
        )


@dataclass
class Workflow:
    """A loaded, validated workflow. Treated as immutable from here on."""
    schema_version: int
    workflow_id: str
    start_id: str
    steps: dict[str, Step]
