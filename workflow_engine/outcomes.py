"""Step outcomes — the closed set of things a step can do to control flow.

Three cases. The engine handles each in one branch of a `match`. Adding a
fourth outcome later is a deliberate, visible change — every match site
will need to be updated, which is the right behaviour.
"""
from dataclasses import dataclass
from typing import Literal, Union


@dataclass(frozen=True)
class Continue: 
    """Step finished cleanly. Engine follows the step's `next_id` pointer. static"""


@dataclass(frozen=True)
class Goto: 
    """Step picked a branch. Engine jumps to this step id next. dynamic step for condtions and maybe for loops"""
    step_id: str


@dataclass(frozen=True)
class Exit:
    """Step terminated the workflow."""
    status: Literal["success", "fail"]


StepOutcome = Union[Continue, Goto, Exit]
