"""HTTP transport (httpx): retries, failover, and generic request support."""

from __future__ import annotations

import time
from dataclasses import dataclass

import httpx

from apollo_client.config import ApolloClientConfig
from apollo_client.errors import ApolloTransportError

_RETRYABLE_STATUS = frozenset({429, 502, 503, 504})


def _join_base_and_path(base: str, path: str) -> str:
    b = base.rstrip("/")
    p = path if path.startswith("/") else f"/{path}"
    return f"{b}{p}"


def _build_timeout(config: ApolloClientConfig) -> httpx.Timeout:
    return httpx.Timeout(
        connect=config.timeout_connect_s,
        read=config.timeout_read_s,
        write=config.timeout_read_s,
        pool=config.timeout_total_s,
    )


def _default_headers(config: ApolloClientConfig) -> dict[str, str]:
    h = dict(config.headers)
    if config.bearer_token:
        h["Authorization"] = f"Bearer {config.bearer_token}"
    return h


@dataclass(frozen=True, slots=True)
class _BaseAttemptOutcome:
    """Result of exhausting retries for one base URL."""

    response: httpx.Response | None
    transport_error: httpx.TransportError | None


class Transport:
    """Sync HTTP layer with GET retries and optional multi-base failover."""

    def __init__(self, config: ApolloClientConfig) -> None:
        self._config = config
        self._client: httpx.Client | None = None

    def _ensure_client(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(
                timeout=_build_timeout(self._config),
                verify=self._config.verify_tls,
                headers=_default_headers(self._config),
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

    def _backoff_seconds(self, attempt_index: int) -> float:
        base = self._config.retry_backoff_base_s * (2**attempt_index)
        return min(base, self._config.retry_backoff_max_s)

    def _attempts_for_base(
        self,
        method: str,
        url: str,
        *,
        params: dict[str, object] | None = None,
        json_body: dict[str, object] | None = None,
        headers: dict[str, str] | None = None,
        retryable: bool,
    ) -> _BaseAttemptOutcome:
        last_retryable: httpx.Response | None = None
        for attempt in range(self._config.max_attempts):
            try:
                response = self._ensure_client().request(
                    method=method,
                    url=url,
                    params=params,
                    json=json_body,
                    headers=headers,
                )
            except httpx.TransportError as exc:
                last_retryable = None
                if attempt < self._config.max_attempts - 1:
                    time.sleep(self._backoff_seconds(attempt))
                    continue
                return _BaseAttemptOutcome(response=None, transport_error=exc)
            if 200 <= response.status_code < 300:
                return _BaseAttemptOutcome(response=response, transport_error=None)
            if retryable and response.status_code in _RETRYABLE_STATUS:
                last_retryable = response
                if attempt < self._config.max_attempts - 1:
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
