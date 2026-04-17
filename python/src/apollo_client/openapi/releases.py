from __future__ import annotations

from apollo_client.openapi._common import ensure_dict, request_json
from apollo_client.openapi.routing import (
    latest_active_release_path,
    releases_collection_path,
    rollback_release_path,
)
from apollo_client.transport import Transport


def release_namespace(
    transport: Transport,
    base_urls: tuple[str, ...],
    app_id: str,
    cluster: str,
    namespace: str,
    release_title: str,
    release_comment: str = "",
    *,
    env: str | None = None,
    released_by: str | None = None,
) -> dict:
    path = releases_collection_path(env, app_id, cluster, namespace)
    body: dict[str, object]
    if env:
        body = {
            "releaseTitle": release_title,
            "releaseComment": release_comment,
            "releasedBy": released_by or "apollo-config-client",
        }
    else:
        body = {"releaseTitle": release_title, "releaseComment": release_comment}
    return ensure_dict(
        request_json(transport, base_urls, "POST", path, operation="release_namespace", body=body)
    )


def get_latest_active_release(
    transport: Transport,
    base_urls: tuple[str, ...],
    app_id: str,
    cluster: str,
    namespace: str,
    *,
    env: str | None = None,
) -> dict:
    path = latest_active_release_path(env, app_id, cluster, namespace)
    return ensure_dict(
        request_json(
            transport, base_urls, "GET", path, operation="get_latest_active_release"
        )
    )


def rollback_release(
    transport: Transport,
    base_urls: tuple[str, ...],
    env: str,
    release_id: str,
    operator: str,
) -> dict:
    path = rollback_release_path(env, release_id)
    params: dict[str, object] = {"operator": operator}
    return ensure_dict(
        request_json(
            transport,
            base_urls,
            "PUT",
            path,
            operation="rollback_release",
            params=params,
        )
    )
