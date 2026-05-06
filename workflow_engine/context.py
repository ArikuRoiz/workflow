"""Execution context — the mutable bag a step works against.

Variables and output buffer are owned here, not in the step. Steps stay
stateless; one Step instance is reused across runs. The only per-run state
lives on the context.

External services (HTTP, filesystem) are injected as Protocols so steps
are testable without touching the network or disk.
"""
from dataclasses import dataclass, field
from typing import Any, Protocol


class HttpClient(Protocol):
    """Whatever call_service uses to talk to the outside world."""

    def get(self, url: str) -> str:
        ...


class FileReader(Protocol):
    """Whatever read_file / if_file_exists use to touch the filesystem."""

    def read(self, path: str) -> str:
        ...

    def exists(self, path: str) -> bool:
        ...


@dataclass
class ExecutionContext:
    variables: dict[str, Any] = field(default_factory=dict)
    output: list[str] = field(default_factory=list)
    http: HttpClient | None = None
    files: FileReader | None = None

    def resolve(self, ref: dict) -> Any:
        """Resolve a tagged value reference.

        The schema tags every value as either {"var": name} or {"literal": x}.
        This is the single chokepoint for that resolution — used by if_equals,
        set_variable, print, and anywhere else that accepts "variable or value".
        """
        if "literal" in ref:
            return ref["literal"]
        if "var" in ref:
            # Returning None for a missing variable is intentional: keeps
            # if_equals comparisons against unset vars working without raising.
            # If we want stricter behaviour later, raise here.
            return self.variables.get(ref["var"])
        raise ValueError(f"bad value ref (expected 'var' or 'literal'): {ref!r}")

    def require_http(self) -> HttpClient:
        """Return the injected HTTP client, or raise a uniform error if absent.

        Centralizes the null-guard that call_service would otherwise duplicate.
        """
        if self.http is None:
            raise RuntimeError(
                "step requires an HTTP client on the ExecutionContext"
            )
        return self.http

    def require_files(self) -> FileReader:
        """Return the injected file reader, or raise a uniform error if absent.

        Centralizes the null-guard that read_file / if_file_exists would
        otherwise duplicate.
        """
        if self.files is None:
            raise RuntimeError(
                "step requires a FileReader on the ExecutionContext"
            )
        return self.files
