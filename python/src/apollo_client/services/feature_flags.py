"""Parse ``feature-flags`` namespace string values to booleans."""

from __future__ import annotations

_TRUE = frozenset({"true", "1", "yes"})
_FALSE = frozenset({"false", "0", "no", ""})


def parse_feature_flags(configurations: dict[str, str]) -> dict[str, bool]:
    """Map keys to booleans (case-insensitive).

    True: ``true``, ``1``, ``yes``. False: ``false``, ``0``, ``no``, empty string.
    Other values become ``False``.
    """
    result: dict[str, bool] = {}
    for key, raw in configurations.items():
        token = raw.strip().lower()
        if token in _TRUE:
            result[key] = True
        elif token in _FALSE:
            result[key] = False
        else:
            result[key] = False
    return result
