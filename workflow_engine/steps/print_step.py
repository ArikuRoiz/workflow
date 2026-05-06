"""print step."""
from ..context import ExecutionContext
from ..outcomes import Continue, StepOutcome
from .base import Step
from .registry import register


@register
class PrintStep(Step):
    type = "print"

    def __init__(self, step_id: str, value: dict, next_id: str):
        super().__init__(step_id, next_id=next_id)
        self.value = value  # ValueRef: {"var": ...} or {"literal": ...}

    def execute(self, ctx: ExecutionContext) -> StepOutcome:
        ctx.output.append(str(ctx.resolve(self.value)))
        return Continue()

    @classmethod
    def from_json(cls, step_id: str, raw: dict) -> "PrintStep":
        return cls(
            step_id=step_id,
            value=raw["value"],
            next_id=raw["next"],
        )
