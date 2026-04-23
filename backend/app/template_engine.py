from __future__ import annotations

from typing import Any


class SafeDict(dict):
    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


def _stringify(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        return ", ".join(str(item) for item in value if item not in (None, ""))
    if isinstance(value, dict):
        return ", ".join(f"{key}: {val}" for key, val in value.items())
    return str(value)


def render_template(template: str, incident: dict[str, Any], extra_context: dict[str, Any] | None = None) -> str:
    context = {key: _stringify(value) for key, value in incident.items()}
    context.update({key: _stringify(value) for key, value in (extra_context or {}).items()})
    return template.format_map(SafeDict(context))
