"""Shared OpenAPI request helpers."""

from __future__ import annotations

import json

from apollo_client.errors import ApolloApiError, ApolloValidationError
from apollo_client.redaction import redact_sensitive
from apollo_client.transport import Transport


def request_json(
    transport: Transport,
    base_urls: tuple[str, ...],
    method: str,
    path: str,
    *,
    operation: str,
    body: dict[str, object] | None = None,
    params: dict[str, object] | None = None,
) -> dict | list[dict]:
    response = transport.request_path(
        method,
        path,
        operation=operation,
        json_body=body,
        params=params,
        base_urls_override=base_urls,
        retryable=method.upper() in {"GET", "HEAD", "OPTIONS"},
    )
    snippet = response.text[:4000]
    ctx = {"operation": operation, "status_code": response.status_code, "path": path}
    if response.status_code >= 400:
        safe = redact_sensitive(snippet)
        details = safe if isinstance(safe, str) else json.dumps(safe)
        raise ApolloApiError(
            f"openapi HTTP {response.status_code}",
            context={**ctx, "retryable": response.status_code in (429, 502, 503, 504)},
            details=details,
        )
    if 200 <= response.status_code < 300 and not response.text.strip():
        return {}
    try:
        payload = response.json()
    except ValueError as exc:
        raise ApolloValidationError(
            "openapi response body is not valid JSON",
            context={**ctx, "retryable": False},
            details=str(redact_sensitive(snippet)),
        ) from exc
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        return payload
    raise ApolloValidationError(
        "openapi response JSON must be object or list",
        context={**ctx, "retryable": False},
        details=str(redact_sensitive(snippet)),
    )


def ensure_dict(payload: dict | list[dict]) -> dict:
    if isinstance(payload, dict):
        return payload
    raise ApolloValidationError("expected object response", context={"retryable": False})


def ensure_list(payload: dict | list[dict]) -> list[dict]:
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        return [payload]
    raise ApolloValidationError("expected list response", context={"retryable": False})
