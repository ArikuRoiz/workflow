"""call_service step."""
from ..context import ExecutionContext
from ..outcomes import Continue, StepOutcome
from .base import Step
from .registry import register


@register
class CallServiceStep(Step):
    type = "call_service"

    def __init__(self, step_id: str, url: str, store_in: str, next_id: str):
        super().__init__(step_id, next_id=next_id)
        self.url = url
        self.store_in = store_in

    def execute(self, ctx: ExecutionContext) -> StepOutcome:
        ctx.variables[self.store_in] = ctx.require_http().get(self.url)
        return Continue()

    @classmethod
    def from_json(cls, step_id: str, raw: dict) -> "CallServiceStep":
        return cls(
            step_id=step_id,
            url=raw["url"],
            store_in=raw["store_in"],
            next_id=raw["next"],
        )
