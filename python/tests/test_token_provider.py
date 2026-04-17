"""Token provider implementations."""

from __future__ import annotations

import time

import pytest

from apollo_client.token_provider import RefreshingPortalTokenProvider, StaticTokenProvider


def test_static_tokens() -> None:
    p = StaticTokenProvider(config_service="a", portal="b")
    assert p.config_service_token() == "a"
    assert p.portal_token() == "b"


def test_refreshing_provider_config_service_token() -> None:
    p = RefreshingPortalTokenProvider(
        initial_portal_token="p",
        refresh=lambda: "n",
        config_service_token="cs",
    )
    assert p.config_service_token() == "cs"


def test_static_defaults() -> None:
    p = StaticTokenProvider()
    assert p.config_service_token() is None
    assert p.portal_token() is None


def test_refreshing_success() -> None:
    calls = {"n": 0}

    def refresh() -> str:
        calls["n"] += 1
        return f"t{calls['n']}"

    p = RefreshingPortalTokenProvider(
        initial_portal_token="t0",
        refresh=refresh,
        max_refresh_attempts=2,
        circuit_break_failures=99,
    )
    assert p.portal_token() == "t0"
    assert p.force_refresh() == "t1"


def test_refreshing_succeeds_after_transient_failures() -> None:
    n = {"c": 0}

    def refresh() -> str:
        n["c"] += 1
        if n["c"] < 3:
            raise RuntimeError("transient")
        return "ok-token"

    p = RefreshingPortalTokenProvider(
        initial_portal_token="x",
        refresh=refresh,
        max_refresh_attempts=5,
        circuit_break_failures=99,
        backoff_base_s=0.01,
        backoff_max_s=0.02,
    )
    assert p.force_refresh() == "ok-token"


def test_refreshing_sets_circuit_after_failures(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.token_provider.time.sleep", lambda _s: None)

    def bad() -> str:
        raise RuntimeError("fail")

    p = RefreshingPortalTokenProvider(
        initial_portal_token="x",
        refresh=bad,
        max_refresh_attempts=4,
        circuit_break_failures=2,
        backoff_base_s=0.01,
        backoff_max_s=0.02,
    )
    with pytest.raises(RuntimeError, match="exhausted"):
        p.force_refresh()
    assert p._open_until > 0  # type: ignore[attr-defined]


def test_refreshing_exhausted() -> None:
    def bad() -> str:
        raise RuntimeError("nope")

    p = RefreshingPortalTokenProvider(
        initial_portal_token="x",
        refresh=bad,
        max_refresh_attempts=2,
        circuit_break_failures=99,
        backoff_base_s=0.01,
        backoff_max_s=0.02,
    )
    with pytest.raises(RuntimeError, match="exhausted"):
        p.force_refresh()


def test_portal_token_none_when_circuit_cooldown() -> None:
    p = RefreshingPortalTokenProvider(
        initial_portal_token="x",
        refresh=lambda: "y",
        circuit_break_failures=99,
    )
    p._open_until = time.monotonic() + 99999.0  # type: ignore[attr-defined]
    assert p.portal_token() is None


def test_refreshing_circuit_open() -> None:
    p = RefreshingPortalTokenProvider(
        initial_portal_token="x",
        refresh=lambda: "y",
        circuit_break_failures=1,
        circuit_break_cooldown_s=3600.0,
    )
    p._open_until = time.monotonic() + 99999.0  # type: ignore[attr-defined]
    assert p.portal_token() is None
    with pytest.raises(RuntimeError, match="circuit"):
        p.force_refresh()
