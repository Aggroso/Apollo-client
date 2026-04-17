"""Pluggable tokens for Config Service vs Portal (static or refreshable)."""

from __future__ import annotations

import random
import time
from collections.abc import Callable
from typing import Protocol, runtime_checkable


@runtime_checkable
class ApolloTokenProvider(Protocol):
    """Supply tokens for runtime (Config Service) and admin (Portal) HTTP."""

    def config_service_token(self) -> str | None:
        """Bearer value for Config Service (without ``Bearer `` prefix)."""

    def portal_token(self) -> str | None:
        """Token for Portal OpenAPI (without prefix unless using raw header mode)."""


class StaticTokenProvider:
    """Fixed tokens (optional split between Config Service and Portal)."""

    def __init__(
        self,
        *,
        config_service: str | None = None,
        portal: str | None = None,
    ) -> None:
        self._cfg = config_service
        self._portal = portal

    def config_service_token(self) -> str | None:
        return self._cfg

    def portal_token(self) -> str | None:
        return self._portal


class RefreshingPortalTokenProvider:
    """Portal token with bounded refresh, backoff, and fail-closed semantics.

    Never logs the raw token on failure. Subclass or pass ``refresh`` callable
    that returns a new access string (or raises).
    """

    def __init__(
        self,
        *,
        initial_portal_token: str,
        refresh: Callable[[], str],
        config_service_token: str | None = None,
        max_refresh_attempts: int = 3,
        backoff_base_s: float = 0.5,
        backoff_max_s: float = 8.0,
        circuit_break_failures: int = 5,
        circuit_break_cooldown_s: float = 60.0,
    ) -> None:
        self._portal = initial_portal_token
        self._refresh = refresh
        self._cfg = config_service_token
        self._max = max(1, max_refresh_attempts)
        self._backoff_base = backoff_base_s
        self._backoff_max = backoff_max_s
        self._cb_failures = circuit_break_failures
        self._cb_cooldown = circuit_break_cooldown_s
        self._fail_streak = 0
        self._open_until: float = 0.0

    def config_service_token(self) -> str | None:
        return self._cfg

    def portal_token(self) -> str | None:
        now = time.monotonic()
        if now < self._open_until:
            return None
        return self._portal

    def force_refresh(self) -> str:
        """Obtain a new portal token with retry/backoff; updates cache or raises."""
        if time.monotonic() < self._open_until:
            msg = "portal token provider circuit is open"
            raise RuntimeError(msg)
        last_exc: BaseException | None = None
        for attempt in range(self._max):
            try:
                self._portal = self._refresh()
                self._fail_streak = 0
                return self._portal
            except BaseException as exc:
                last_exc = exc
                self._fail_streak += 1
                if self._fail_streak >= self._cb_failures:
                    self._open_until = time.monotonic() + self._cb_cooldown
                time.sleep(
                    min(
                        self._backoff_max,
                        self._backoff_base * (2**attempt) + random.random() * 0.05,
                    )
                )
        msg = "portal token refresh exhausted"
        assert last_exc is not None
        raise RuntimeError(msg) from last_exc
