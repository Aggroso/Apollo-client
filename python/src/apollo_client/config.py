"""Configuration models for read and OpenAPI write clients."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class ApolloClientConfig:
    """Immutable settings for Config Service access.

    Merge policy, ``Settings``, and ``.env`` loading stay in the application; this type
    only describes how to reach Apollo and how hard to try.

    Portal (OpenAPI) uses ``openapi_base_url`` and optional ``portal_env`` for
    env-prefixed routes. Optional ``openapi_timeout_*`` / ``openapi_max_attempts``
    override Portal transport only; when unset, Config Service defaults apply.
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
    portal_env: str | None = None
    openapi_timeout_connect_s: float | None = None
    openapi_timeout_read_s: float | None = None
    openapi_timeout_total_s: float | None = None
    openapi_max_attempts: int | None = None
    openapi_retry_backoff_base_s: float | None = None
    openapi_retry_backoff_max_s: float | None = None
    openapi_authorization_bearer: bool = True
    openapi_use_legacy_paths: bool = False
    correlation_header_name: str | None = None
    correlation_id_supplier: Callable[[], str] | None = None
    metrics_hook: Callable[[str, float, bool, int | None], None] | None = None
    token_provider: object | None = None

    def __post_init__(self) -> None:
        if self.max_attempts < 1:
            msg = "max_attempts must be >= 1"
            raise ValueError(msg)
        if self.openapi_max_attempts is not None and self.openapi_max_attempts < 1:
            msg = "openapi_max_attempts must be >= 1 when set"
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
