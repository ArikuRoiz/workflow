"""Workflow loader and validator.

Reads JSON, builds Step instances via the registry, and runs every static
check before returning. The engine should never have to handle a malformed
workflow at runtime — load fails loudly instead.

Validation collects ALL problems before raising, not one-at-a-time. A bad
workflow file should produce one structured error listing every issue, not
a debugging-archaeology session.
"""
import json
from collections import deque

# Side-effect import: populates the step registry by importing every step
# module. After this line every known step `type` is registered.
from . import steps  # noqa: F401
from .steps import registry
from .steps.base import Step
from .workflow import ValidationError, Workflow

# Re-export for callers that keep importing from this module.
__all__ = ["load_workflow", "ValidationError", "Workflow"]


# JSON keys we treat as out-edges. If we add new edge types later (e.g. a
# `next_error` for try/catch steps), add them here.
_EDGE_KEYS = ("next", "next_true", "next_false")


def _outgoing(raw_step: dict) -> list[str]:
    """Out-edges of a raw step dict, in declaration order."""
    return [raw_step[k] for k in _EDGE_KEYS if k in raw_step]


def load_workflow(path: str) -> Workflow:
    """Load + validate a workflow JSON file. Raises ValidationError on any issue."""
    with open(path) as f:
        raw = json.load(f)

    problems: list[str] = []

    # 1. Top-level shape -----------------------------------------------------
    if not isinstance(raw, dict):
        raise ValidationError(["workflow root must be a JSON object"])

    schema_version = raw.get("schema_version")
    if schema_version != 1:
        problems.append(
            f"unsupported schema_version: {schema_version!r} (expected 1)"
        )

    workflow_id = raw.get("id")
    if not isinstance(workflow_id, str) or not workflow_id:
        problems.append("missing or non-string 'id'")

    start_id = raw.get("start")
    if not isinstance(start_id, str) or not start_id:
        problems.append("missing or non-string 'start'")

    raw_steps = raw.get("steps")
    if not isinstance(raw_steps, dict) or not raw_steps:
        problems.append("missing or empty 'steps' object")
        # Can't usefully continue without steps.
        raise ValidationError(problems)

    # 2. Build each step via the registry (catches unknown types,
    #    missing required fields per the step's from_json) -------------------
    built: dict[str, Step] = {}
    for step_id, raw_step in raw_steps.items():
        if not isinstance(raw_step, dict):
            problems.append(f"step {step_id!r}: must be a JSON object")
            continue
        try:
            built[step_id] = registry.build(step_id, raw_step)
        except Exception as exc:
            # KeyError, ValueError, etc. surfaced from from_json land here.
            problems.append(f"step {step_id!r}: {exc}")

    # 3. Cross-step reference checks ----------------------------------------
    if isinstance(start_id, str) and start_id and start_id not in built:
        problems.append(f"'start' refers to unknown step: {start_id!r}")

    for step_id, raw_step in raw_steps.items():
        if not isinstance(raw_step, dict):
            continue
        for target in _outgoing(raw_step):
            if target not in built:
                problems.append(
                    f"step {step_id!r}: edge points to unknown step {target!r}"
                )

    # 4. Reachability + every reachable terminal must be an `exit` ----------
    if isinstance(start_id, str) and start_id in built:
        reached: set[str] = set()
        queue = deque([start_id])
        while queue:
            sid = queue.popleft()
            if sid in reached:
                continue
            reached.add(sid)
            for target in _outgoing(raw_steps[sid]):
                if target in built and target not in reached:
                    queue.append(target)

        unreachable = set(built) - reached
        if unreachable:
            problems.append(
                f"unreachable steps from start: {sorted(unreachable)}"
            )

        # A reachable step with zero out-edges must be an `exit`. Anything
        # else is a dangling step (would leave the engine with nowhere to go).
        for sid in reached:
            raw_step = raw_steps[sid]
            if not _outgoing(raw_step) and raw_step.get("type") != "exit":
                problems.append(
                    f"step {sid!r}: terminal but type is not 'exit'"
                )

    if problems:
        raise ValidationError(problems)

    return Workflow(
        schema_version=schema_version,
        workflow_id=workflow_id,
        start_id=start_id,
        steps=built,
    )
