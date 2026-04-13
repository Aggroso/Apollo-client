"""Configuration models for read and OpenAPI write clients."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class ApolloClientConfig:
    """Immutable settings for Config Service access.

    Merge policy, ``Settings``, and ``.env`` loading stay in the application; this type
    only describes how to reach Apollo and how hard to try.
    """

    app_id: str
    cluster: str
    base_urls: Sequence[str] = ()
    timeout_connect_s: float = 5.0
    timeout_read_s: float = 30.0
    timeout_total_s: float = 30.0
    verify_tls: bool = True
    max_attempts: int = 5
    retry_backoff_base_s: float = 0.5
    retry_backoff_max_s: float = 8.0
    headers: Mapping[str, str] = field(default_factory=dict)
    bearer_token: str | None = None
    openapi_base_url: str | None = None
    openapi_token: str | None = None

    def __post_init__(self) -> None:
        if self.max_attempts < 1:
            msg = "max_attempts must be >= 1"
            raise ValueError(msg)


@dataclass(frozen=True, slots=True)
class ApolloOpenAPIConfig:
    """OpenAPI write-surface config (app/cluster optional per call)."""

    openapi_base_url: str
    app_id: str | None = None
    cluster: str | None = None
    timeout_connect_s: float = 5.0
    timeout_read_s: float = 30.0
    timeout_total_s: float = 30.0
    verify_tls: bool = True
    headers: Mapping[str, str] = field(default_factory=dict)
    openapi_token: str | None = None
