"""exit step."""
from ..context import ExecutionContext
from ..outcomes import Exit, StepOutcome
from .base import Step
from .registry import register


@register
class ExitStep(Step):
    type = "exit"

    def __init__(self, step_id: str, status: str):
        super().__init__(step_id, next_id=None)
        self.status = status

    def execute(self, ctx: ExecutionContext) -> StepOutcome:
        return Exit(self.status)

    @classmethod
    def from_json(cls, step_id: str, raw: dict) -> "ExitStep":
        status = raw["status"]
        if status not in ("success", "fail"):
            raise ValueError(
                f"exit step {step_id!r}: status must be 'success' or 'fail', got {status!r}"
            )
        return cls(step_id=step_id, status=status)
