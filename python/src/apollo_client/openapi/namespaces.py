from __future__ import annotations

from apollo_client.openapi._common import ensure_dict, ensure_list, request_json
from apollo_client.openapi.routing import (
    namespace_detail_path,
    namespace_lock_path,
    namespaces_collection_path,
)
from apollo_client.transport import Transport


def create_namespace(
    transport: Transport,
    base_urls: tuple[str, ...],
    app_id: str,
    cluster: str,
    namespace: str,
    namespace_type: str,
    *,
    env: str | None = None,
) -> dict:
    path = namespaces_collection_path(env, app_id, cluster)
    body: dict[str, object] = {"name": namespace, "format": namespace_type}
    return ensure_dict(
        request_json(transport, base_urls, "POST", path, operation="create_namespace", body=body)
    )


def get_namespace(
    transport: Transport,
    base_urls: tuple[str, ...],
    app_id: str,
    cluster: str,
    namespace: str,
    *,
    env: str | None = None,
) -> dict:
    path = namespace_detail_path(env, app_id, cluster, namespace)
    return ensure_dict(request_json(transport, base_urls, "GET", path, operation="get_namespace"))


def list_namespaces(
    transport: Transport,
    base_urls: tuple[str, ...],
    app_id: str,
    cluster: str,
    *,
    env: str | None = None,
) -> list[dict]:
    path = namespaces_collection_path(env, app_id, cluster)
    return ensure_list(request_json(transport, base_urls, "GET", path, operation="list_namespaces"))


def delete_namespace(
    transport: Transport,
    base_urls: tuple[str, ...],
    app_id: str,
    cluster: str,
    namespace: str,
    *,
    env: str | None = None,
) -> dict:
    path = namespace_detail_path(env, app_id, cluster, namespace)
    return ensure_dict(
        request_json(transport, base_urls, "DELETE", path, operation="delete_namespace")
    )


def get_namespace_lock(
    transport: Transport,
    base_urls: tuple[str, ...],
    env: str,
    app_id: str,
    cluster: str,
    namespace: str,
) -> dict:
    path = namespace_lock_path(env, app_id, cluster, namespace)
    return ensure_dict(
        request_json(transport, base_urls, "GET", path, operation="get_namespace_lock")
    )
