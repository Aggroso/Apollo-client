from __future__ import annotations

from apollo_client.openapi._common import ensure_dict, request_json
from apollo_client.transport import Transport


def _item_path(app_id: str, cluster: str, namespace: str) -> str:
    return f"/openapi/v1/apps/{app_id}/clusters/{cluster}/namespaces/{namespace}/items"


def get_item(
    transport: Transport,
    base_urls: tuple[str, ...],
    app_id: str,
    cluster: str,
    namespace: str,
    key: str,
) -> dict:
    return ensure_dict(
        request_json(
            transport,
            base_urls,
            "GET",
            f"{_item_path(app_id, cluster, namespace)}/{key}",
            operation="get_item",
        )
    )


def create_item(
    transport: Transport,
    base_urls: tuple[str, ...],
    app_id: str,
    cluster: str,
    namespace: str,
    key: str,
    value: str,
) -> dict:
    body = {"key": key, "value": value}
    return ensure_dict(
        request_json(
            transport,
            base_urls,
            "POST",
            _item_path(app_id, cluster, namespace),
            operation="create_item",
            body=body,
        )
    )


def update_item(
    transport: Transport,
    base_urls: tuple[str, ...],
    app_id: str,
    cluster: str,
    namespace: str,
    key: str,
    value: str,
) -> dict:
    body = {"value": value}
    return ensure_dict(
        request_json(
            transport,
            base_urls,
            "PUT",
            f"{_item_path(app_id, cluster, namespace)}/{key}",
            operation="update_item",
            body=body,
        )
    )


def delete_item(
    transport: Transport,
    base_urls: tuple[str, ...],
    app_id: str,
    cluster: str,
    namespace: str,
    key: str,
) -> dict:
    return ensure_dict(
        request_json(
            transport,
            base_urls,
            "DELETE",
            f"{_item_path(app_id, cluster, namespace)}/{key}",
            operation="delete_item",
        )
    )


def create_or_update_item(
    transport: Transport,
    base_urls: tuple[str, ...],
    app_id: str,
    cluster: str,
    namespace: str,
    key: str,
    value: str,
) -> dict:
    try:
        return update_item(transport, base_urls, app_id, cluster, namespace, key, value)
    except Exception:
        return create_item(transport, base_urls, app_id, cluster, namespace, key, value)
