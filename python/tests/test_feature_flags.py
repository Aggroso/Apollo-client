"""Feature flag parsing."""

from __future__ import annotations

from apollo_client.services.feature_flags import parse_feature_flags


def test_true_variants() -> None:
    assert parse_feature_flags({"a": "true", "b": "TRUE", "c": "1", "d": "yes"}) == {
        "a": True,
        "b": True,
        "c": True,
        "d": True,
    }


def test_false_variants() -> None:
    assert parse_feature_flags({"a": "false", "b": "0", "c": "no", "d": "", "e": "  FALSE  "}) == {
        "a": False,
        "b": False,
        "c": False,
        "d": False,
        "e": False,
    }


def test_unknown_is_false() -> None:
    assert parse_feature_flags({"x": "maybe"}) == {"x": False}
