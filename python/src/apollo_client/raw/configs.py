"""Raw ``GET /configs/{appId}/{cluster}/{namespace}``."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from pydantic import ValidationError

from apollo_client.errors import ApolloApiError, ApolloValidationError
from apollo_client.models import ConfigServiceResponse
from apollo_client.redaction import redact_sensitive

if TYPE_CHECKING:
    from apollo_client.transport import Transport


def config_path(app_id: str, cluster: str, namespace: str) -> str:
    """Relative path for one namespace (leading slash)."""
    return f"/configs/{app_id}/{cluster}/{namespace}"


def get_config(
    transport: Transport,
    app_id: str,
    cluster: str,
    namespace: str,
) -> ConfigServiceResponse:
    """Fetch one namespace from Config Service."""
    path = config_path(app_id, cluster, namespace)
    response = transport.get_path(path, operation="get_config")
    ctx = {
        "operation": "get_config",
        "path": path,
        "status_code": response.status_code,
    }
    snippet = response.text[:4000]

    if response.status_code >= 400:
        redacted = redact_sensitive(snippet)
        details = redacted if isinstance(redacted, str) else json.dumps(redacted)
        raise ApolloApiError(
            f"config service HTTP {response.status_code}",
            context={
                **ctx,
                "retryable": response.status_code in (429, 502, 503, 504),
            },
            details=details,
        )

    try:
        payload = response.json()
    except ValueError as exc:
        raise ApolloValidationError(
            "response body is not valid JSON",
            context={**ctx, "retryable": False},
            details=str(redact_sensitive(snippet)),
        ) from exc

    if not isinstance(payload, dict):
        raise ApolloValidationError(
            "response JSON must be an object",
            context={**ctx, "retryable": False},
            details=str(redact_sensitive(snippet)),
        )

    try:
        return ConfigServiceResponse.model_validate(payload)
    except ValidationError as exc:
        raise ApolloValidationError(
            "response JSON failed validation",
            context={**ctx, "retryable": False},
            details=str(redact_sensitive(str(exc))),
        ) from exc
