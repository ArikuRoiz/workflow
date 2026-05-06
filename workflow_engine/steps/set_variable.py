"""set_variable step."""
from ..context import ExecutionContext
from ..outcomes import Continue, StepOutcome
from .base import Step
from .registry import register


@register
class SetVariableStep(Step):
    type = "set_variable"

    def __init__(self, step_id: str, name: str, value: dict, next_id: str):
        super().__init__(step_id, next_id=next_id)
        self.name = name
        self.value = value  # ValueRef: {"var": ...} or {"literal": ...}

    def execute(self, ctx: ExecutionContext) -> StepOutcome:
        ctx.variables[self.name] = ctx.resolve(self.value)
        return Continue()

    @classmethod
    def from_json(cls, step_id: str, raw: dict) -> "SetVariableStep":
        return cls(
            step_id=step_id,
            name=raw["name"],
            value=raw["value"],
            next_id=raw["next"],
        )
