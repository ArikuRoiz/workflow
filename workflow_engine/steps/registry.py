"""Step registry — open/closed extension point for new step types.

Adding a new step is one class + one @register decorator. The engine and
loader stay untouched.
"""
from .base import Step

_REGISTRY: dict[str, type[Step]] = {}


def register(step_cls: type[Step]) -> type[Step]:
    """Decorator: register a Step subclass under its `type` string."""
    if not getattr(step_cls, "type", None):
        raise ValueError(f"{step_cls.__name__} must set a `type` class attribute")
    if step_cls.type in _REGISTRY:
        raise ValueError(f"step type already registered: {step_cls.type!r}")
    _REGISTRY[step_cls.type] = step_cls
    return step_cls


def build(step_id: str, raw: dict) -> Step:
    """Construct the right Step subclass from a raw JSON step dict."""
    type_name = raw.get("type")
    if type_name is None:
        raise ValueError(f"step {step_id!r}: missing 'type' field")
    cls = _REGISTRY.get(type_name)
    if cls is None:
        raise ValueError(f"step {step_id!r}: unknown step type {type_name!r}")
    return cls.from_json(step_id, raw)


def known_types() -> list[str]:
    """Useful for error messages and tests."""
    return sorted(_REGISTRY)
