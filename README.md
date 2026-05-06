# Workflow evaluator

A small, sync engine that reads a JSON-described workflow, walks it as a
directed graph, and returns `(status, output, variables)`.

This is a POC built against the engineering-interview prompt. The focus is
**design clarity**, not feature volume — the prompt explicitly says
"we don't expect working, or even compiling, code. feel free to write
comments instead of trivial stuff."

## Layout

```
workflow_engine/
  outcomes.py        Continue / Goto / Exit  (closed set of step outcomes)
  context.py         ExecutionContext + injected HTTP / FileReader protocols
  loader.py          load_workflow(path) -> Workflow  (parse + validate)
  engine.py          Engine.run(workflow, ctx) -> ExecutionResult
  persistence.py     SQLite recorder (optional)
  steps/
    base.py          Step ABC
    registry.py      @register decorator + build(step_id, raw)
    set_variable.py  one file per step type — registered via decorator
    call_service.py
    read_file.py
    print_step.py
    if_equals.py
    if_file_exists.py
    exit_step.py
examples/
  weather.json       the PDF's example workflow rendered in the schema
```

## Workflow JSON schema (v1)

```jsonc
{
  "schema_version": 1,
  "id": "weather-check",
  "start": "s1",
  "steps": {
    "s1": { "type": "...", "next": "s2" },
    "s2": { "type": "if_equals", "left": {...}, "right": {...},
            "next_true": "...", "next_false": "..." },
    "...": { "type": "exit", "status": "success" }
  }
}
```

Key choices:

- `steps` is a **map keyed by step id**, not an array. `next` pointers are
  ids; map gives O(1) lookup and the JSON order is irrelevant.
- Branching is **two pointers** (`next_true` / `next_false`), not nested
  then/else. The frontend wires arrows freely — adjacency by id can
  represent merges and back-edges; nested ASTs cannot.
- Variable references are **explicitly tagged**: `{"var": "weather"}` vs
  `{"literal": "hot"}`. No sigil convention, no string-parsing edge cases.
- `exit` steps have **no `next` field** — terminal by structure, not by
  special-casing in the engine.
- `schema_version` at the top so the format can evolve without breaking
  old workflows.

## Step contract

```python
class Step(ABC):
    type: ClassVar[str]
    def execute(self, ctx: ExecutionContext) -> StepOutcome: ...
    @classmethod
    def from_json(cls, step_id: str, raw: dict) -> "Step": ...
```

`StepOutcome` is one of `Continue`, `Goto(step_id)`, `Exit(status)` — the
closed set of things a step can do to control flow. The engine handles each
in one branch.

Steps are **stateless**: one instance built per step at load, reused across
runs. All per-run state lives on `ExecutionContext` (variables, output
buffer, injected services).

## Validation (load-time)

Before any step runs, `load_workflow` rejects:

- `start` not in `steps`
- any `next` / `next_true` / `next_false` pointing nowhere
- unknown step types (anything not in the registry)
- branching steps missing one branch
- non-branching, non-exit steps missing `next`
- unreachable steps from `start`
- paths that never reach an `exit`

All problems collected and reported at once, not one-at-a-time.

## To make this production-worthy

(Per the prompt: "describe what you'll do to make it production-worthy.")

**`call_service` is the danger zone** — non-deterministic, slow, can fail.
For the POC it's a one-line synchronous HTTP GET. For production:
configurable timeout (per-step + global), retry policy with exponential
backoff for idempotent verbs only, response size cap to prevent OOM, TLS
verification on by default, auth/secret material injected via context (never
in the workflow JSON), structured error mapping (timeout vs 5xx vs DNS).

**`read_file` security** — allow-list of root paths, file size cap,
no symlink following by default, explicit path-traversal rejection. In a
multi-worker world, files are per-host: replace with an artifact store
(S3) that the workflow references by handle.

**Concurrency, the right way** — the engine is sync inside one execution
because workflows are sequential. To handle many concurrent workflows,
run a worker pool consuming executions from a queue; workers stay
stateless because each execution's state is in the DB. (Not "rewrite the
engine async" — that's the wrong axis.)

**Runtime safety** — `max_steps` cap (default 10,000) and a wall-clock
timeout per execution; both kill runaway workflows that static validation
can't catch (e.g. a back-edge that's always taken).

**Observability** — structured logs keyed on `execution_id` + `step_id`;
metrics for run count by status, p99 step latency, p99 workflow latency.
A `step_executions` table (one row per step) is the difference between
"why did the 3am workflow fail" being a 5-minute query vs a one-day archaeology.

**Schema evolution** — `schema_version` already in place. Migration
strategy: keep loaders for old versions, refuse to run the highest version
against an older engine, log loudly.

**Step extensibility** — the `@register` decorator means new step types
are one class + one line, no engine changes. This is the change axis the
prompt called out ("more and more steps").

**Secrets** — `call_service` auth tokens come from a secret store (env or
KMS), threaded through the context. Never serialized into the workflow
JSON, never logged.

**Tests** — each step against a fake context (fake HTTP, fake FS).
Engine against in-memory workflows. Integration: a real HTTP server in a
fixture, a tmpdir for files. The injected-protocol design makes this
straightforward.
