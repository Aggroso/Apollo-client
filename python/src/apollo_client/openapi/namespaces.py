from __future__ import annotations

from apollo_client.openapi._common import ensure_dict, ensure_list, request_json
from apollo_client.transport import Transport


def create_namespace(
    transport: Transport,
    base_urls: tuple[str, ...],
    app_id: str,
    cluster: str,
    namespace: str,
    namespace_type: str,
) -> dict:
    path = f"/openapi/v1/apps/{app_id}/clusters/{cluster}/namespaces"
    body = {"name": namespace, "format": namespace_type}
    return ensure_dict(
        request_json(transport, base_urls, "POST", path, operation="create_namespace", body=body)
    )


def get_namespace(
    transport: Transport, base_urls: tuple[str, ...], app_id: str, cluster: str, namespace: str
) -> dict:
    path = f"/openapi/v1/apps/{app_id}/clusters/{cluster}/namespaces/{namespace}"
    return ensure_dict(request_json(transport, base_urls, "GET", path, operation="get_namespace"))


def list_namespaces(
    transport: Transport, base_urls: tuple[str, ...], app_id: str, cluster: str
) -> list[dict]:
    path = f"/openapi/v1/apps/{app_id}/clusters/{cluster}/namespaces"
    return ensure_list(request_json(transport, base_urls, "GET", path, operation="list_namespaces"))


def delete_namespace(
    transport: Transport, base_urls: tuple[str, ...], app_id: str, cluster: str, namespace: str
) -> dict:
    path = f"/openapi/v1/apps/{app_id}/clusters/{cluster}/namespaces/{namespace}"
    return ensure_dict(
        request_json(transport, base_urls, "DELETE", path, operation="delete_namespace")
    )
