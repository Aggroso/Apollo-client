"""OpenAPI URL builders: legacy (no env) vs env-prefixed (platform doc)."""

from __future__ import annotations

from urllib.parse import quote


def _require_env(env: str | None) -> str:
    if not env:
        msg = "portal_env or explicit env= is required for this OpenAPI call"
        raise ValueError(msg)
    return env


def namespace_lock_path(env: str, app_id: str, cluster: str, namespace: str) -> str:
    e = _require_env(env)
    return (
        f"/openapi/v1/envs/{e}/apps/{app_id}/clusters/{cluster}/namespaces/{namespace}/lock"
    )


def items_collection_path(
    env: str | None, app_id: str, cluster: str, namespace: str
) -> str:
    if env:
        e = _require_env(env)
        return (
            f"/openapi/v1/envs/{e}/apps/{app_id}/clusters/{cluster}"
            f"/namespaces/{namespace}/items"
        )
    return f"/openapi/v1/apps/{app_id}/clusters/{cluster}/namespaces/{namespace}/items"


def item_key_path(
    env: str | None, app_id: str, cluster: str, namespace: str, key: str
) -> str:
    enc = quote(key, safe="")
    return f"{items_collection_path(env, app_id, cluster, namespace)}/{enc}"


def releases_collection_path(
    env: str | None, app_id: str, cluster: str, namespace: str
) -> str:
    if env:
        e = _require_env(env)
        return (
            f"/openapi/v1/envs/{e}/apps/{app_id}/clusters/{cluster}"
            f"/namespaces/{namespace}/releases"
        )
    return (
        f"/openapi/v1/apps/{app_id}/clusters/{cluster}/namespaces/{namespace}/releases"
    )


def latest_active_release_path(
    env: str | None, app_id: str, cluster: str, namespace: str
) -> str:
    """Upstream doc shows ``releases/ latest``; we use a single slash (no space)."""
    return f"{releases_collection_path(env, app_id, cluster, namespace)}/latest"


def rollback_release_path(env: str, release_id: str) -> str:
    e = _require_env(env)
    return f"/openapi/v1/envs/{e}/releases/{release_id}/rollback"


def namespaces_collection_path(env: str | None, app_id: str, cluster: str) -> str:
    if env:
        e = _require_env(env)
        return f"/openapi/v1/envs/{e}/apps/{app_id}/clusters/{cluster}/namespaces"
    return f"/openapi/v1/apps/{app_id}/clusters/{cluster}/namespaces"


def namespace_detail_path(
    env: str | None, app_id: str, cluster: str, namespace: str
) -> str:
    if env:
        e = _require_env(env)
        return (
            f"/openapi/v1/envs/{e}/apps/{app_id}/clusters/{cluster}/namespaces/{namespace}"
        )
    return f"/openapi/v1/apps/{app_id}/clusters/{cluster}/namespaces/{namespace}"
