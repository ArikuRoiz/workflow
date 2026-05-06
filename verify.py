"""End-to-end verification of the workflow engine POC.

Runs three scenarios against the locked design:

    1. The PDF's weather example via examples/weather.json with a fake http
       client. Expected: status=success, destination=beach.
    2. A workflow that hits the max_steps cap (infinite loop) — must fail
       cleanly with the cap error, not hang.
    3. A malformed workflow — must be rejected at load with a useful error.

Run:  python verify.py
Exits 0 on all-pass, 1 on any failure.
"""
import json
import sys
import tempfile
from pathlib import Path

from workflow_engine.context import ExecutionContext
from workflow_engine.engine import Engine
from workflow_engine.loader import load_workflow, ValidationError


# ---------- Fakes (the whole point of injected protocols) ------------------

class FakeHttp:
    def __init__(self, responses: dict[str, str]):
        self._responses = responses
        self.calls: list[str] = []

    def get(self, url: str) -> str:
        self.calls.append(url)
        try:
            return self._responses[url]
        except KeyError:
            raise RuntimeError(f"FakeHttp got unexpected URL: {url!r}")


class FakeFiles:
    def __init__(self, files: dict[str, str]):
        self._files = files

    def read(self, path: str) -> str:
        return self._files[path]

    def exists(self, path: str) -> bool:
        return path in self._files


# ---------- Helpers --------------------------------------------------------

PASS, FAIL = "PASS", "FAIL"


def report(name: str, ok: bool, detail: str = "") -> bool:
    print(f"  [{PASS if ok else FAIL}] {name}" + (f" — {detail}" if detail else ""))
    return ok


# ---------- Scenarios ------------------------------------------------------

def scenario_weather() -> bool:
    print("scenario 1: PDF weather example, hot path")
    wf = load_workflow("examples/weather.json")

    ctx = ExecutionContext(
        http=FakeHttp({"https://weather.com/forecast": "hot"}),
    )
    result = Engine().run(wf, ctx)

    ok = True
    ok &= report(
        "status=success",
        result.status == "success",
        f"got status={result.status!r}, error={result.error!r}",
    )
    ok &= report(
        "weather variable captured",
        result.variables.get("weather") == "hot",
    )
    ok &= report(
        "destination set on hot branch",
        result.variables.get("destination") == "beach",
    )
    ok &= report(
        "no print output on success branch",
        result.output == [],
        f"got output={result.output!r}",
    )
    return ok


def scenario_weather_cold() -> bool:
    print("scenario 1b: same workflow, cold path")
    wf = load_workflow("examples/weather.json")

    ctx = ExecutionContext(
        http=FakeHttp({"https://weather.com/forecast": "cold"}),
    )
    result = Engine().run(wf, ctx)

    ok = True
    ok &= report(
        "status=fail (cold branch ends in exit fail)",
        result.status == "fail",
        f"got status={result.status!r}",
    )
    ok &= report(
        "print output captured",
        result.output == ["too cold"],
        f"got output={result.output!r}",
    )
    ok &= report(
        "destination NOT set on cold branch",
        "destination" not in result.variables,
    )
    return ok


def scenario_infinite_loop() -> bool:
    """A workflow that bounces between two states forever — should be killed
    by max_steps, not hang the process."""
    print("scenario 2: infinite loop killed by max_steps cap")
    raw = {
        "schema_version": 1,
        "id": "loop",
        "start": "a",
        "steps": {
            "a": {"type": "set_variable", "name": "x",
                  "value": {"literal": 1}, "next": "b"},
            "b": {"type": "set_variable", "name": "x",
                  "value": {"literal": 2}, "next": "a"},
        },
    }
    # Validation: this workflow has no exit, so loader should reject it.
    # The "no path reaches an exit" check catches it; both nodes have
    # out-edges (so the dangling-non-exit check doesn't fire), but neither
    # is type 'exit' and a cycle that never reaches one is the real failure.
    # Since we don't currently check "every path eventually reaches exit"
    # statically (only "every reachable terminal is exit"), the loader
    # WILL accept this workflow — and the engine's max_steps cap is what
    # saves us. That's the contract we want to verify.
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False
    ) as f:
        json.dump(raw, f)
        path = f.name
    try:
        wf = load_workflow(path)
    finally:
        Path(path).unlink()

    result = Engine(max_steps=50).run(wf)
    ok = True
    ok &= report("status=fail", result.status == "fail")
    ok &= report(
        "error mentions max_steps cap",
        result.error is not None and "max_steps" in result.error,
        f"got error={result.error!r}",
    )
    return ok


def scenario_malformed() -> bool:
    """A workflow with multiple structural problems — loader must collect
    them all and raise a single ValidationError."""
    print("scenario 3: malformed workflow rejected at load")
    raw = {
        "schema_version": 1,
        "id": "bad",
        "start": "missing_step",  # bad: not in steps
        "steps": {
            "a": {"type": "unknown_step_type"},  # bad: unknown type
            "b": {"type": "set_variable", "name": "x",
                  "value": {"literal": 1}, "next": "nowhere"},  # bad: dangling
            "c": {"type": "exit", "status": "success"},  # unreachable from start
        },
    }
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False
    ) as f:
        json.dump(raw, f)
        path = f.name
    try:
        try:
            load_workflow(path)
        except ValidationError as exc:
            problems_text = "\n".join(exc.problems)
            ok = True
            ok &= report(
                "rejected with ValidationError",
                True,
            )
            ok &= report(
                "reports unknown step type",
                "unknown_step_type" in problems_text,
            )
            ok &= report(
                "reports dangling next pointer",
                "nowhere" in problems_text,
            )
            ok &= report(
                "reports unknown start",
                "missing_step" in problems_text,
            )
            return ok
        else:
            return report("loader should have raised ValidationError", False)
    finally:
        Path(path).unlink()


def main() -> int:
    print("=" * 60)
    print("Workflow engine end-to-end verification")
    print("=" * 60)

    scenarios = [
        scenario_weather,
        scenario_weather_cold,
        scenario_infinite_loop,
        scenario_malformed,
    ]

    all_ok = True
    for s in scenarios:
        all_ok &= s()
        print()

    print("=" * 60)
    print("RESULT:", "ALL PASS" if all_ok else "FAILURES ABOVE")
    print("=" * 60)
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
