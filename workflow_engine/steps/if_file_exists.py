"""if_file_exists step."""
from ..context import ExecutionContext
from ..outcomes import Goto, StepOutcome
from .base import Step
from .registry import register


@register
class IfFileExistsStep(Step):
    type = "if_file_exists"

    def __init__(self, step_id: str, path: str, next_true: str, next_false: str):
        super().__init__(step_id, next_id=None)
        self.path = path
        self.next_true = next_true
        self.next_false = next_false

    def execute(self, ctx: ExecutionContext) -> StepOutcome:
        if ctx.require_files().exists(self.path):
            return Goto(self.next_true)
        return Goto(self.next_false)

    @classmethod
    def from_json(cls, step_id: str, raw: dict) -> "IfFileExistsStep":
        return cls(
            step_id=step_id,
            path=raw["path"],
            next_true=raw["next_true"],
            next_false=raw["next_false"],
        )
