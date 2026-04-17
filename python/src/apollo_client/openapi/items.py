from __future__ import annotations

from apollo_client.errors import ApolloApiError
from apollo_client.openapi._common import ensure_dict, request_json
from apollo_client.openapi.routing import item_key_path, items_collection_path
from apollo_client.transport import Transport


def get_item(
    transport: Transport,
    base_urls: tuple[str, ...],
    app_id: str,
    cluster: str,
    namespace: str,
    key: str,
    *,
    env: str | None = None,
) -> dict:
    path = item_key_path(env, app_id, cluster, namespace, key)
    return ensure_dict(
        request_json(transport, base_urls, "GET", path, operation="get_item")
    )


def create_item(
    transport: Transport,
    base_urls: tuple[str, ...],
    app_id: str,
    cluster: str,
    namespace: str,
    key: str,
    value: str,
    *,
    env: str | None = None,
    created_by: str | None = None,
    comment: str | None = None,
) -> dict:
    path = items_collection_path(env, app_id, cluster, namespace)
    body: dict[str, object]
    if env:
        body = {
            "key": key,
            "value": value,
            "dataChangeCreatedBy": created_by or "apollo-config-client",
        }
        if comment is not None:
            body["comment"] = comment
    else:
        body = {"key": key, "value": value}
    return ensure_dict(
        request_json(transport, base_urls, "POST", path, operation="create_item", body=body)
    )


def update_item(
    transport: Transport,
    base_urls: tuple[str, ...],
    app_id: str,
    cluster: str,
    namespace: str,
    key: str,
    value: str,
    *,
    env: str | None = None,
    modified_by: str | None = None,
    comment: str | None = None,
    create_if_not_exists: bool | None = None,
) -> dict:
    path = item_key_path(env, app_id, cluster, namespace, key)
    params: dict[str, object] | None = None
    if env and create_if_not_exists is not None:
        params = {"createIfNotExists": create_if_not_exists}
    body: dict[str, object]
    if env:
        body = {
            "key": key,
            "value": value,
            "dataChangeLastModifiedBy": modified_by or "apollo-config-client",
        }
        if comment is not None:
            body["comment"] = comment
    else:
        body = {"value": value}
    return ensure_dict(
        request_json(
            transport,
            base_urls,
            "PUT",
            path,
            operation="update_item",
            body=body,
            params=params,
        )
    )


def delete_item(
    transport: Transport,
    base_urls: tuple[str, ...],
    app_id: str,
    cluster: str,
    namespace: str,
    key: str,
    *,
    env: str | None = None,
    operator: str | None = None,
) -> dict:
    path = item_key_path(env, app_id, cluster, namespace, key)
    params: dict[str, object] | None = None
    if env:
        params = {"operator": operator or "apollo-config-client"}
    return ensure_dict(
        request_json(
            transport,
            base_urls,
            "DELETE",
            path,
            operation="delete_item",
            params=params,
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
    *,
    env: str | None = None,
    created_by: str | None = None,
    modified_by: str | None = None,
) -> dict:
    try:
        return update_item(
            transport,
            base_urls,
            app_id,
            cluster,
            namespace,
            key,
            value,
            env=env,
            modified_by=modified_by or created_by,
        )
    except ApolloApiError as exc:
        if exc.context.get("status_code") == 404:
            return create_item(
                transport,
                base_urls,
                app_id,
                cluster,
                namespace,
                key,
                value,
                env=env,
                created_by=created_by,
            )
        raise


def list_items_paged(
    transport: Transport,
    base_urls: tuple[str, ...],
    env: str,
    app_id: str,
    cluster: str,
    namespace: str,
    *,
    page: int = 0,
    size: int = 50,
) -> dict:
    path = items_collection_path(env, app_id, cluster, namespace)
    params: dict[str, object] = {"page": page, "size": size}
    return ensure_dict(
        request_json(
            transport,
            base_urls,
            "GET",
            path,
            operation="list_items_paged",
            params=params,
        )
    )


def get_item_by_encoded_key(
    transport: Transport,
    base_urls: tuple[str, ...],
    env: str,
    app_id: str,
    cluster: str,
    namespace: str,
    key_base64: str,
) -> dict:
    """Fetch item when ``key`` is already encoded for the URL segment (opaque segment)."""
    e = env
    path = (
        f"/openapi/v1/envs/{e}/apps/{app_id}/clusters/{cluster}"
        f"/namespaces/{namespace}/items/{key_base64}"
    )
    return ensure_dict(
        request_json(transport, base_urls, "GET", path, operation="get_item_encoded")
    )
