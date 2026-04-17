"""High-level admin client: ensure semantics, dry-run, apply."""

from __future__ import annotations

from collections.abc import Mapping

from apollo_client.admin.models import KeyMutation, MutationResult, ReconcilePlan
from apollo_client.config import ApolloClientConfig
from apollo_client.errors import ApolloApiError
from apollo_client.openapi import apps, items, namespaces, releases
from apollo_client.transport import Transport


def _require_env(cfg: ApolloClientConfig) -> str:
    if not cfg.portal_env:
        msg = "portal_env must be set on ApolloClientConfig for ApolloAdminClient env operations"
        raise ValueError(msg)
    return cfg.portal_env


class ApolloAdminClient:
    """Ensure-style admin operations (Portal OpenAPI, env-aware)."""

    def __init__(self, config: ApolloClientConfig) -> None:
        if not config.openapi_base_url:
            raise ValueError("openapi_base_url is required for ApolloAdminClient")
        self.config = config
        self._transport = Transport(config, portal=True)
        self._bases = (config.openapi_base_url,)

    def close(self) -> None:
        self._transport.close()

    def __enter__(self) -> ApolloAdminClient:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def ensure_app(self, app_id: str, name: str | None = None) -> MutationResult:
        """Create app if missing; otherwise unchanged."""
        out = MutationResult()
        try:
            apps.get_app(self._transport, self._bases, app_id)
            out.unchanged = True
        except ApolloApiError as exc:
            if exc.context.get("status_code") != 404:
                out.errors.append(str(exc))
                return out
            apps.create_app(self._transport, self._bases, app_id, name)
            out.created = True
        return out

    def ensure_namespace(
        self,
        app_id: str,
        cluster: str,
        namespace: str,
        namespace_type: str = "properties",
        *,
        env: str | None = None,
    ) -> MutationResult:
        e = env or self.config.portal_env
        out = MutationResult()
        try:
            namespaces.get_namespace(
                self._transport, self._bases, app_id, cluster, namespace, env=e
            )
            out.unchanged = True
        except ApolloApiError as exc:
            if exc.context.get("status_code") != 404:
                out.errors.append(str(exc))
                return out
            namespaces.create_namespace(
                self._transport,
                self._bases,
                app_id,
                cluster,
                namespace,
                namespace_type,
                env=e,
            )
            out.created = True
        return out

    def _list_all_items(
        self, env: str, app_id: str, cluster: str, namespace: str
    ) -> dict[str, str]:
        merged: dict[str, str] = {}
        page = 0
        size = 50
        while True:
            payload = items.list_items_paged(
                self._transport,
                self._bases,
                env,
                app_id,
                cluster,
                namespace,
                page=page,
                size=size,
            )
            content = payload.get("content") or []
            for row in content:
                if isinstance(row, dict) and "key" in row and "value" in row:
                    merged[str(row["key"])] = str(row["value"])
            total = int(payload.get("total") or 0)
            if not content:
                break
            page += 1
            if page * size >= total:
                break
        return merged

    def dry_run_reconcile(
        self,
        app_id: str,
        cluster: str,
        namespace: str,
        desired: Mapping[str, str],
        *,
        env: str | None = None,
    ) -> ReconcilePlan:
        """Compare desired key/value map to Portal (requires env + pagination)."""
        e = env or self.config.portal_env
        if not e:
            raise ValueError("dry_run_reconcile requires portal_env or env=")
        plan = ReconcilePlan()
        current = self._list_all_items(e, app_id, cluster, namespace)
        for k, v in desired.items():
            if k not in current:
                plan.would_create_items.append(k)
            elif current[k] != v:
                plan.would_update_items.append(k)
        for k in current:
            if k not in desired:
                plan.would_delete_items.append(k)
        if plan.would_create_items or plan.would_update_items or plan.would_delete_items:
            plan.would_publish = True
        return plan

    def apply_plan(
        self,
        plan: ReconcilePlan,
        app_id: str,
        cluster: str,
        namespace: str,
        desired: Mapping[str, str],
        *,
        env: str | None = None,
        publish: bool = True,
        fail_fast: bool = True,
        created_by: str | None = None,
        modified_by: str | None = None,
        release_title: str = "apply_plan",
        release_comment: str = "",
        released_by: str | None = None,
    ) -> MutationResult:
        """Execute a reconcile plan (typically after :meth:`dry_run_reconcile`)."""
        e = env or self.config.portal_env
        if not e:
            raise ValueError("apply_plan requires portal_env or env=")
        result = MutationResult()
        if not (
            plan.would_create_items
            or plan.would_update_items
            or plan.would_delete_items
        ):
            result.unchanged = True
            return result

        for key in plan.would_create_items:
            try:
                items.create_item(
                    self._transport,
                    self._bases,
                    app_id,
                    cluster,
                    namespace,
                    key,
                    desired[key],
                    env=e,
                    created_by=created_by,
                )
                result.per_key.append(KeyMutation(key, "created"))
                result.created = True
            except ApolloApiError as exc:
                result.per_key.append(KeyMutation(key, "failed", str(exc)))
                result.errors.append(f"{key}: {exc}")
                if fail_fast:
                    return result

        for key in plan.would_update_items:
            try:
                items.update_item(
                    self._transport,
                    self._bases,
                    app_id,
                    cluster,
                    namespace,
                    key,
                    desired[key],
                    env=e,
                    modified_by=modified_by or created_by,
                )
                result.per_key.append(KeyMutation(key, "updated"))
                result.updated = True
            except ApolloApiError as exc:
                result.per_key.append(KeyMutation(key, "failed", str(exc)))
                result.errors.append(f"{key}: {exc}")
                if fail_fast:
                    return result

        for key in plan.would_delete_items:
            try:
                items.delete_item(
                    self._transport,
                    self._bases,
                    app_id,
                    cluster,
                    namespace,
                    key,
                    env=e,
                )
                result.per_key.append(KeyMutation(key, "updated"))
                result.updated = True
            except ApolloApiError as exc:
                result.per_key.append(KeyMutation(key, "failed", str(exc)))
                result.errors.append(f"{key}: {exc}")
                if fail_fast:
                    return result

        if publish and (result.created or result.updated):
            rel = releases.release_namespace(
                self._transport,
                self._bases,
                app_id,
                cluster,
                namespace,
                release_title,
                release_comment,
                env=e,
                released_by=released_by or modified_by or created_by,
            )
            result.raw["release"] = rel
            rid = rel.get("id") or rel.get("releaseId")
            if rid is not None:
                result.published_release_id = str(rid)
        return result

    def ensure_namespace_items(
        self,
        app_id: str,
        cluster: str,
        namespace: str,
        key_values: Mapping[str, str],
        *,
        env: str | None = None,
        publish: bool = True,
        fail_fast: bool = True,
        release_title: str = "ensure_namespace_items",
        release_comment: str = "",
        released_by: str | None = None,
        created_by: str | None = None,
        modified_by: str | None = None,
        chunk_size: int = 50,
    ) -> MutationResult:
        """Ensure keys match ``key_values`` (env + pagination). Optional chunking for ordering."""
        _ = chunk_size  # reserved for future batching; apply uses full plan
        plan = self.dry_run_reconcile(app_id, cluster, namespace, key_values, env=env)
        return self.apply_plan(
            plan,
            app_id,
            cluster,
            namespace,
            key_values,
            env=env,
            publish=publish,
            fail_fast=fail_fast,
            created_by=created_by,
            modified_by=modified_by,
            release_title=release_title,
            release_comment=release_comment,
            released_by=released_by,
        )

    def get_namespace_lock(
        self, app_id: str, cluster: str, namespace: str, *, env: str | None = None
    ) -> dict:
        e = env or _require_env(self.config)
        return namespaces.get_namespace_lock(
            self._transport, self._bases, e, app_id, cluster, namespace
        )

    def list_items_paged(
        self,
        app_id: str,
        cluster: str,
        namespace: str,
        *,
        env: str | None = None,
        page: int = 0,
        size: int = 50,
    ) -> dict:
        e = env or _require_env(self.config)
        return items.list_items_paged(
            self._transport, self._bases, e, app_id, cluster, namespace, page=page, size=size
        )

    def get_latest_active_release(
        self, app_id: str, cluster: str, namespace: str, *, env: str | None = None
    ) -> dict:
        e = env or self.config.portal_env
        return releases.get_latest_active_release(
            self._transport, self._bases, app_id, cluster, namespace, env=e
        )

    def rollback_release(self, release_id: str, operator: str, *, env: str | None = None) -> dict:
        e = env or _require_env(self.config)
        return releases.rollback_release(
            self._transport, self._bases, e, release_id, operator
        )
