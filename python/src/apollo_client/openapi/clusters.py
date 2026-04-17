from __future__ import annotations

from apollo_client.openapi._common import ensure_dict, ensure_list, request_json
from apollo_client.transport import Transport


def create_cluster(
    transport: Transport, base_urls: tuple[str, ...], app_id: str, cluster: str
) -> dict:
    path = f"/openapi/v1/apps/{app_id}/clusters"
    body: dict[str, object] = {"name": cluster}
    return ensure_dict(
        request_json(transport, base_urls, "POST", path, operation="create_cluster", body=body)
    )


def get_cluster(
    transport: Transport, base_urls: tuple[str, ...], app_id: str, cluster: str
) -> dict:
    path = f"/openapi/v1/apps/{app_id}/clusters/{cluster}"
    return ensure_dict(request_json(transport, base_urls, "GET", path, operation="get_cluster"))


def list_clusters(transport: Transport, base_urls: tuple[str, ...], app_id: str) -> list[dict]:
    path = f"/openapi/v1/apps/{app_id}/clusters"
    return ensure_list(request_json(transport, base_urls, "GET", path, operation="list_clusters"))


def delete_cluster(
    transport: Transport, base_urls: tuple[str, ...], app_id: str, cluster: str
) -> dict:
    path = f"/openapi/v1/apps/{app_id}/clusters/{cluster}"
    return ensure_dict(
        request_json(transport, base_urls, "DELETE", path, operation="delete_cluster")
    )
