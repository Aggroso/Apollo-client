from __future__ import annotations

from apollo_client.openapi._common import ensure_dict, ensure_list, request_json
from apollo_client.transport import Transport


def create_app(
    transport: Transport, base_urls: tuple[str, ...], app_id: str, name: str | None = None
) -> dict:
    body: dict[str, object] = {"appId": app_id, "name": name or app_id}
    return ensure_dict(
        request_json(
            transport, base_urls, "POST", "/openapi/v1/apps", operation="create_app", body=body
        )
    )


def get_app(transport: Transport, base_urls: tuple[str, ...], app_id: str) -> dict:
    return ensure_dict(
        request_json(transport, base_urls, "GET", f"/openapi/v1/apps/{app_id}", operation="get_app")
    )


def list_apps(transport: Transport, base_urls: tuple[str, ...]) -> list[dict]:
    return ensure_list(
        request_json(transport, base_urls, "GET", "/openapi/v1/apps", operation="list_apps")
    )


def delete_app(transport: Transport, base_urls: tuple[str, ...], app_id: str) -> dict:
    return ensure_dict(
        request_json(
            transport, base_urls, "DELETE", f"/openapi/v1/apps/{app_id}", operation="delete_app"
        )
    )
