"""Workflow engine: receives JSON-described workflows and runs them.

Public surface:

    load_workflow(path) -> Workflow             parse + validate a JSON file
    Workflow                                    the loaded, validated form
    ValidationError                             raised by load_workflow

    Engine().run(workflow, ctx) -> Result       walk the graph
    ExecutionContext                            mutable bag steps work against
    ExecutionResult                             status, output, variables
"""
from .context import ExecutionContext
from .engine import Engine, ExecutionResult
from .loader import load_workflow
from .workflow import ValidationError, Workflow

__all__ = [
    "Engine",
    "ExecutionContext",
    "ExecutionResult",
    "ValidationError",
    "Workflow",
    "load_workflow",
]
