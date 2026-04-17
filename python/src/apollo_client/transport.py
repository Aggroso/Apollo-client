"""HTTP transport (httpx): retries, failover, and generic request support."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, cast

import httpx

from apollo_client.config import ApolloClientConfig
from apollo_client.errors import ApolloTransportError
from apollo_client.token_provider import ApolloTokenProvider

_RETRYABLE_STATUS = frozenset({429, 502, 503, 504})


@dataclass(frozen=True, slots=True)
class _BaseAttemptOutcome:
    """Result of exhausting retries for one base URL."""

    response: httpx.Response | None
    transport_error: httpx.TransportError | None


def _join_base_and_path(base: str, path: str) -> str:
    b = base.rstrip("/")
    p = path if path.startswith("/") else f"/{path}"
    return f"{b}{p}"


class Transport:
    """Sync HTTP layer with GET retries and optional multi-base failover."""

    def __init__(self, config: ApolloClientConfig, *, portal: bool = False) -> None:
        self._config = config
        self._portal = portal
        self._client: httpx.Client | None = None

    def _connect_timeout(self) -> float:
        c = self._config
        if self._portal and c.openapi_timeout_connect_s is not None:
            return c.openapi_timeout_connect_s
        return c.timeout_connect_s

    def _read_timeout(self) -> float:
        c = self._config
        if self._portal and c.openapi_timeout_read_s is not None:
            return c.openapi_timeout_read_s
        return c.timeout_read_s

    def _pool_timeout(self) -> float:
        c = self._config
        if self._portal and c.openapi_timeout_total_s is not None:
            return c.openapi_timeout_total_s
        return c.timeout_total_s

    def _max_attempts(self) -> int:
        c = self._config
        if self._portal and c.openapi_max_attempts is not None:
            return c.openapi_max_attempts
        return c.max_attempts

    def _build_timeout(self) -> httpx.Timeout:
        return httpx.Timeout(
            connect=self._connect_timeout(),
            read=self._read_timeout(),
            write=self._read_timeout(),
            pool=self._pool_timeout(),
        )

    def _backoff_seconds(self, attempt_index: int) -> float:
        c = self._config
        if self._portal:
            base = (c.openapi_retry_backoff_base_s or c.retry_backoff_base_s) * (
                2**attempt_index
            )
            cap = c.openapi_retry_backoff_max_s or c.retry_backoff_max_s
        else:
            base = c.retry_backoff_base_s * (2**attempt_index)
            cap = c.retry_backoff_max_s
        return float(min(base, cap))

    def _default_headers(self) -> dict[str, str]:
        h = dict(self._config.headers)
        provider = self._config.token_provider
        if self._portal:
            token: str | None = None
            if provider is not None and isinstance(provider, ApolloTokenProvider):
                token = provider.portal_token()
            if token is None:
                token = self._config.openapi_token or self._config.bearer_token
            if token:
                if self._config.openapi_authorization_bearer:
                    h["Authorization"] = f"Bearer {token}"
                else:
                    h["Authorization"] = token
        else:
            token = None
            if provider is not None and isinstance(provider, ApolloTokenProvider):
                token = provider.config_service_token()
            if token is None:
                token = self._config.bearer_token
            if token:
                h["Authorization"] = f"Bearer {token}"
        ch = self._config.correlation_header_name
        gen = self._config.correlation_id_supplier
        if ch and gen:
            h[ch] = gen()
        return h

    def _ensure_client(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(
                timeout=self._build_timeout(),
                verify=self._config.verify_tls,
                headers=self._default_headers(),
            )
        return self._client

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None

    def __enter__(self) -> Transport:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def _attempts_for_base(
        self,
        method: str,
        url: str,
        *,
        operation: str,
        params: dict[str, object] | None = None,
        json_body: dict[str, object] | None = None,
        headers: dict[str, str] | None = None,
        retryable: bool,
    ) -> _BaseAttemptOutcome:
        last_retryable: httpx.Response | None = None
        max_att = self._max_attempts()
        for attempt in range(max_att):
            t0 = time.perf_counter()
            try:
                merged = dict(self._default_headers())
                if headers:
                    merged.update(headers)
                response = self._ensure_client().request(
                    method=method,
                    url=url,
                    params=cast(Any, params),
                    json=cast(Any, json_body),
                    headers=merged,
                )
            except httpx.TransportError as exc:
                elapsed = time.perf_counter() - t0
                hook = self._config.metrics_hook
                if hook:
                    hook(operation, elapsed, False, None)
                last_retryable = None
                if attempt < max_att - 1:
                    time.sleep(self._backoff_seconds(attempt))
                    continue
                return _BaseAttemptOutcome(response=None, transport_error=exc)
            elapsed = time.perf_counter() - t0
            hook = self._config.metrics_hook
            if hook:
                ok = 200 <= response.status_code < 300
                hook(operation, elapsed, ok, response.status_code)
            if 200 <= response.status_code < 300:
                return _BaseAttemptOutcome(response=response, transport_error=None)
            if retryable and response.status_code in _RETRYABLE_STATUS:
                last_retryable = response
                if attempt < max_att - 1:
                    time.sleep(self._backoff_seconds(attempt))
                    continue
                return _BaseAttemptOutcome(response=last_retryable, transport_error=None)
            return _BaseAttemptOutcome(response=response, transport_error=None)
        raise AssertionError("unreachable")  # pragma: no cover

    def request_path(
        self,
        method: str,
        path: str,
        *,
        operation: str,
        params: dict[str, object] | None = None,
        json_body: dict[str, object] | None = None,
        headers: dict[str, str] | None = None,
        base_urls_override: list[str] | tuple[str, ...] | None = None,
        retryable: bool | None = None,
    ) -> httpx.Response:
        normalized_method = method.upper()
        bases = list(self._config.base_urls)
        if base_urls_override is not None:
            bases = list(base_urls_override)
        elif self._portal and self._config.openapi_base_url:
            bases = [self._config.openapi_base_url]
        if not bases:
            raise ApolloTransportError(
                "no base_urls configured",
                context={"operation": operation, "path": path, "retryable": False},
            )
        retry_flag = normalized_method in {"GET", "HEAD", "OPTIONS"}
        if retryable is not None:
            retry_flag = retryable

        last_transport: httpx.TransportError | None = None

        for base_idx, base in enumerate(bases):
            url = _join_base_and_path(base, path)
            outcome = self._attempts_for_base(
                normalized_method,
                url,
                operation=operation,
                params=params,
                json_body=json_body,
                headers=headers,
                retryable=retry_flag,
            )
            if outcome.response is not None:
                return outcome.response
            last_transport = outcome.transport_error
            if base_idx < len(bases) - 1:
                continue

        if last_transport is not None:
            raise ApolloTransportError(
                str(last_transport),
                context={
                    "operation": operation,
                    "path": path,
                    "base_index": len(bases) - 1,
                    "retryable": True,
                },
            ) from last_transport
        raise ApolloTransportError(  # pragma: no cover — defensive; logic above covers bases
            "exhausted base_urls and retries",
            context={"operation": operation, "path": path, "retryable": False},
        )

    def get_path(self, path: str, *, operation: str = "get_config") -> httpx.Response:
        return self.request_path("GET", path, operation=operation)
