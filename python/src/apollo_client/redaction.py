"""Redact sensitive values before logging or attaching to exceptions."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from typing import Any

# Keys containing these substrings (case-insensitive) have values replaced.
_SENSITIVE_KEY_FRAGMENTS: tuple[str, ...] = (
    "client_secret",
    "api_key",
    "password",
    "jwt",
    "token",
    "secret",
    "authorization",
    "credential",
)

# Obvious bearer patterns in plain text.
_BEARER_PATTERN = re.compile(r"(?i)(bearer\s+)([a-z0-9._~+/=-]+)")


def _key_is_sensitive(key: str) -> bool:
    lower = key.lower()
    return any(frag in lower for frag in _SENSITIVE_KEY_FRAGMENTS)


def _redact_mapping(data: Mapping[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in data.items():
        sk = str(key)
        if _key_is_sensitive(sk):
            out[sk] = "***"
        elif isinstance(value, Mapping):
            out[sk] = _redact_mapping(value)
        elif isinstance(value, list):
            out[sk] = [
                _redact_mapping(item) if isinstance(item, Mapping) else item for item in value
            ]
        else:
            out[sk] = value
    return out


def _redact_plain_text(text: str) -> str:
    return _BEARER_PATTERN.sub(r"\1***", text)


def redact_sensitive(data: str | Mapping[str, Any]) -> str | dict[str, Any]:
    """Return a redacted copy safe for logs and exception ``details``."""
    if isinstance(data, Mapping):
        return _redact_mapping(data)
    if not isinstance(data, str):
        return str(data)
    stripped = data.strip()
    if stripped.startswith("{") or stripped.startswith("["):
        try:
            parsed = json.loads(data)
        except json.JSONDecodeError:
            return _redact_plain_text(data)
        if isinstance(parsed, dict):
            return json.dumps(_redact_mapping(parsed))
        return _redact_plain_text(data)
    return _redact_plain_text(data)
