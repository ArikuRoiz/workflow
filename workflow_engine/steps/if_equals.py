"""if_equals step."""
from ..context import ExecutionContext
from ..outcomes import Goto, StepOutcome
from .base import Step
from .registry import register


@register
class IfEqualsStep(Step):
    type = "if_equals"

    def __init__(
        self,
        step_id: str,
        left: dict,
        right: dict,
        next_true: str,
        next_false: str,
    ):
        super().__init__(step_id, next_id=None)
        self.left = left
        self.right = right
        self.next_true = next_true
        self.next_false = next_false

    def execute(self, ctx: ExecutionContext) -> StepOutcome:
        if ctx.resolve(self.left) == ctx.resolve(self.right):
            return Goto(self.next_true)
        return Goto(self.next_false)

    @classmethod
    def from_json(cls, step_id: str, raw: dict) -> "IfEqualsStep":
        return cls(
            step_id=step_id,
            left=raw["left"],
            right=raw["right"],
            next_true=raw["next_true"],
            next_false=raw["next_false"],
        )
