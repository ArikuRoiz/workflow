"""Step ABC — the locked interface every step type implements."""
from abc import ABC, abstractmethod
from typing import ClassVar

from ..context import ExecutionContext
from ..outcomes import StepOutcome


class Step(ABC):
    """Abstract step.

    Stateless: built once at workflow load, reused across runs. All per-run
    state lives on the ExecutionContext, never on the step itself.

    Subclasses must:
        - set the class attribute `type` to the JSON discriminator string
        - register themselves with @register
        - implement execute(ctx) and from_json(step_id, raw)
    """
    type: ClassVar[str]

    def __init__(self, step_id: str, next_id: str | None):
        self.step_id = step_id
        # next_id is None for terminal steps (exit) and for branching steps
        # (which carry next_true / next_false instead).
        self.next_id = next_id

    @abstractmethod
    def execute(self, ctx: ExecutionContext) -> StepOutcome:
        """Run this step against the context. Return a control-flow outcome."""

    @classmethod
    @abstractmethod
    def from_json(cls, step_id: str, raw: dict) -> "Step":
        """Build a step instance from its JSON representation."""
