"""SQLite persistence — optional for the POC, mentioned in production notes.

The engine runs without this module. Persistence is a side concern: a thin
recorder that snapshots workflow definitions and execution results.

TODO (task #7):
    - workflow_definitions(id, version, json_blob, created_at)
        immutable; new edits = new version row
    - workflow_executions(execution_id, workflow_id, workflow_version,
                          started_at, finished_at, status,
                          final_variables_json, output_text, error)
    - (production) step_executions per-step rows for debugging - not here
"""

# Stub: no implementation in the POC scaffold. See TODO above.
