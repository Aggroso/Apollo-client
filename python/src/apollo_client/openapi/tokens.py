from __future__ import annotations

from apollo_client.openapi._common import ensure_dict, ensure_list, request_json
from apollo_client.transport import Transport


def create_token(transport: Transport, base_urls: tuple[str, ...], app_id: str, name: str) -> dict:
    path = f"/openapi/v1/apps/{app_id}/tokens"
    return ensure_dict(
        request_json(
            transport, base_urls, "POST", path, operation="create_token", body={"name": name}
        )
    )


def list_tokens(transport: Transport, base_urls: tuple[str, ...], app_id: str) -> list[dict]:
    path = f"/openapi/v1/apps/{app_id}/tokens"
    return ensure_list(request_json(transport, base_urls, "GET", path, operation="list_tokens"))


def revoke_token(
    transport: Transport, base_urls: tuple[str, ...], app_id: str, token_id: str
) -> dict:
    path = f"/openapi/v1/apps/{app_id}/tokens/{token_id}"
    return ensure_dict(request_json(transport, base_urls, "DELETE", path, operation="revoke_token"))
