"""Typed exceptions for Apollo Config Service client operations."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


class ApolloClientError(Exception):
    """Base error for all client failures.

    Subclasses set ``context`` (machine-oriented) and ``details`` (human-oriented,
    pre-redacted for logs and exception messages).
    """

    def __init__(
        self,
        message: str,
        *,
        context: Mapping[str, Any] | None = None,
        details: str | None = None,
    ) -> None:
        super().__init__(message)
        self.context: dict[str, Any] = dict(context or {})
        self.details: str | None = details

    def __str__(self) -> str:
        if self.details:
            return f"{super().__str__()} | details={self.details}"
        return super().__str__()


class ApolloTransportError(ApolloClientError):
    """Network, timeout, TLS, or other transport-layer failure."""

    pass


class ApolloApiError(ApolloClientError):
    """HTTP 4xx/5xx response from Config Service (after transport succeeds)."""

    pass


class ApolloValidationError(ApolloClientError):
    """Malformed JSON or response shape that fails model validation."""

    pass
