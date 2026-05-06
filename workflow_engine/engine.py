"""The graph-walking engine.

Synchronous. One workflow per call. Concurrency at the per-execution
level is the production scale-out story (worker pool consuming from a
queue) — not something this engine handles directly. See README.

Design choices worth defending in review:

  * Single while-loop with a current_id pointer. No recursion: workflow
    depth is unbounded and Python's recursion limit would bite.
  * Closed StepOutcome match: Continue / Goto / Exit. New outcomes are
    a deliberate, breaking change — every match site needs to update.
  * max_steps cap as a runtime guard against loops that static
    validation can't catch (e.g. a back-edge that's always taken).
  * Exceptions inside a step do NOT crash the engine. They become a
    failed ExecutionResult with the error captured.
  * ExecutionResult builds via factory methods that defensively copy
    output/variables — the result never aliases the live context.
"""
from dataclasses import dataclass
from typing import Any, Literal

from .context import ExecutionContext
from .outcomes import Continue, Exit, Goto
from .workflow import Workflow


DEFAULT_MAX_STEPS = 10_000


@dataclass
class ExecutionResult:
    """What an execution produces.

    Mirrors what the prompt asks for: success/failure, output (from prints),
    and all variables with their values. Built via the factory methods
    below so output/variables are *snapshots* of the context, not aliases.
    """
    status: Literal["success", "fail"]
    output: list[str]
    variables: dict[str, Any]
    error: str | None = None

    @classmethod
    def from_exit(
        cls,
        ctx: ExecutionContext,
        status: Literal["success", "fail"],
    ) -> "ExecutionResult":
        """Built when a step returns Exit. Status comes from the step."""
        return cls(
            status=status,
            output=list(ctx.output),
            variables=dict(ctx.variables),
        )

    @classmethod
    def failure(cls, ctx: ExecutionContext, error: str) -> "ExecutionResult":
        """Built when the engine itself fails (cap, bad goto, step raised)."""
        return cls(
            status="fail",
            output=list(ctx.output),
            variables=dict(ctx.variables),
            error=error,
        )


class Engine:
    """Synchronous, single-execution graph walker."""

    def __init__(self, max_steps: int = DEFAULT_MAX_STEPS):
        self.max_steps = max_steps

    def run(
        self,
        workflow: Workflow,
        ctx: ExecutionContext | None = None,
    ) -> ExecutionResult:
        if ctx is None:
            ctx = ExecutionContext()

        current_id = workflow.start_id
        steps_executed = 0

        while True:
            if steps_executed >= self.max_steps:
                return ExecutionResult.failure(
                    ctx, f"exceeded max_steps cap ({self.max_steps})"
                )

            # Loader has guaranteed current_id is in workflow.steps for the
            # initial start_id. Each Goto branch below also checks before
            # advancing, so we never index with an unknown id here.
            step = workflow.steps[current_id]

            try:
                outcome = step.execute(ctx)
            except Exception as exc:
                return ExecutionResult.failure(
                    ctx, f"step {current_id!r} raised: {exc!r}"
                )

            steps_executed += 1

            match outcome:
                case Exit(status=status):
                    return ExecutionResult.from_exit(ctx, status)

                case Goto(step_id=target):
                    if target not in workflow.steps:
                        # Loader should have caught this; engine double-checks
                        # rather than crashing on KeyError.
                        return ExecutionResult.failure(
                            ctx,
                            f"step {current_id!r}: goto unknown step {target!r}",
                        )
                    current_id = target

                case Continue():
                    if step.next_id is None:
                        return ExecutionResult.failure(
                            ctx,
                            f"step {current_id!r} returned Continue but has no next_id",
                        )
                    current_id = step.next_id

                case _:
                    return ExecutionResult.failure(
                        ctx,
                        f"step {current_id!r} returned unknown outcome: {outcome!r}",
                    )
