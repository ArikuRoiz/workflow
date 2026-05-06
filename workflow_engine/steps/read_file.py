"""read_file step."""
from ..context import ExecutionContext
from ..outcomes import Continue, StepOutcome
from .base import Step
from .registry import register


@register
class ReadFileStep(Step):
    type = "read_file"

    def __init__(self, step_id: str, path: str, store_in: str, next_id: str):
        super().__init__(step_id, next_id=next_id)
        self.path = path
        self.store_in = store_in

    def execute(self, ctx: ExecutionContext) -> StepOutcome:
        ctx.variables[self.store_in] = ctx.require_files().read(self.path)
        return Continue()

    @classmethod
    def from_json(cls, step_id: str, raw: dict) -> "ReadFileStep":
        return cls(
            step_id=step_id,
            path=raw["path"],
            store_in=raw["store_in"],
            next_id=raw["next"],
        )
