"""Facade for Apollo OpenAPI write operations."""

from __future__ import annotations

from apollo_client.config import ApolloClientConfig
from apollo_client.openapi import apps, clusters, items, namespaces, releases, tokens
from apollo_client.transport import Transport


class ApolloOpenAPIClient:
    """Synchronous OpenAPI CRUD facade."""

    def __init__(self, config: ApolloClientConfig) -> None:
        if not config.openapi_base_url:
            raise ValueError("openapi_base_url is required for ApolloOpenAPIClient")
        self.config = config
        self._transport = Transport(config, portal=True)
        self._base_urls = (config.openapi_base_url,)

    def _e(self, env: str | None) -> str | None:
        if self.config.openapi_use_legacy_paths:
            return env
        if env:
            return env
        return self.config.portal_env

    def close(self) -> None:
        self._transport.close()

    def __enter__(self) -> ApolloOpenAPIClient:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def create_app(self, app_id: str, name: str | None = None) -> dict:
        return apps.create_app(self._transport, self._base_urls, app_id, name)

    def get_app(self, app_id: str) -> dict:
        return apps.get_app(self._transport, self._base_urls, app_id)

    def list_apps(self) -> list[dict]:
        return apps.list_apps(self._transport, self._base_urls)

    def delete_app(self, app_id: str) -> dict:
        return apps.delete_app(self._transport, self._base_urls, app_id)

    def create_cluster(self, app_id: str, cluster: str) -> dict:
        return clusters.create_cluster(self._transport, self._base_urls, app_id, cluster)

    def get_cluster(self, app_id: str, cluster: str) -> dict:
        return clusters.get_cluster(self._transport, self._base_urls, app_id, cluster)

    def list_clusters(self, app_id: str) -> list[dict]:
        return clusters.list_clusters(self._transport, self._base_urls, app_id)

    def delete_cluster(self, app_id: str, cluster: str) -> dict:
        return clusters.delete_cluster(self._transport, self._base_urls, app_id, cluster)

    def create_namespace(
        self,
        app_id: str,
        cluster: str,
        namespace: str,
        namespace_type: str = "properties",
        *,
        env: str | None = None,
    ) -> dict:
        return namespaces.create_namespace(
            self._transport,
            self._base_urls,
            app_id,
            cluster,
            namespace,
            namespace_type,
            env=self._e(env),
        )

    def get_namespace(
        self, app_id: str, cluster: str, namespace: str, *, env: str | None = None
    ) -> dict:
        return namespaces.get_namespace(
            self._transport, self._base_urls, app_id, cluster, namespace, env=self._e(env)
        )

    def list_namespaces(self, app_id: str, cluster: str, *, env: str | None = None) -> list[dict]:
        return namespaces.list_namespaces(
            self._transport, self._base_urls, app_id, cluster, env=self._e(env)
        )

    def delete_namespace(
        self, app_id: str, cluster: str, namespace: str, *, env: str | None = None
    ) -> dict:
        return namespaces.delete_namespace(
            self._transport, self._base_urls, app_id, cluster, namespace, env=self._e(env)
        )

    def get_namespace_lock(
        self, app_id: str, cluster: str, namespace: str, *, env: str | None = None
    ) -> dict:
        e = self._e(env)
        if not e:
            raise ValueError(
                "get_namespace_lock requires portal_env, env=, or "
                "openapi_use_legacy_paths=False with env set"
            )
        return namespaces.get_namespace_lock(
            self._transport, self._base_urls, e, app_id, cluster, namespace
        )

    def get_item(
        self, app_id: str, cluster: str, namespace: str, key: str, *, env: str | None = None
    ) -> dict:
        return items.get_item(
            self._transport, self._base_urls, app_id, cluster, namespace, key, env=self._e(env)
        )

    def create_item(
        self,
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
        return items.create_item(
            self._transport,
            self._base_urls,
            app_id,
            cluster,
            namespace,
            key,
            value,
            env=self._e(env),
            created_by=created_by,
            comment=comment,
        )

    def update_item(
        self,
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
        return items.update_item(
            self._transport,
            self._base_urls,
            app_id,
            cluster,
            namespace,
            key,
            value,
            env=self._e(env),
            modified_by=modified_by,
            comment=comment,
            create_if_not_exists=create_if_not_exists,
        )

    def delete_item(
        self,
        app_id: str,
        cluster: str,
        namespace: str,
        key: str,
        *,
        env: str | None = None,
        operator: str | None = None,
    ) -> dict:
        return items.delete_item(
            self._transport,
            self._base_urls,
            app_id,
            cluster,
            namespace,
            key,
            env=self._e(env),
            operator=operator,
        )

    def create_or_update_item(
        self,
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
        return items.create_or_update_item(
            self._transport,
            self._base_urls,
            app_id,
            cluster,
            namespace,
            key,
            value,
            env=self._e(env),
            created_by=created_by,
            modified_by=modified_by,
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
        e = self._e(env)
        if not e:
            raise ValueError("list_items_paged requires portal_env or env=")
        return items.list_items_paged(
            self._transport, self._base_urls, e, app_id, cluster, namespace, page=page, size=size
        )

    def get_latest_active_release(
        self, app_id: str, cluster: str, namespace: str, *, env: str | None = None
    ) -> dict:
        return releases.get_latest_active_release(
            self._transport, self._base_urls, app_id, cluster, namespace, env=self._e(env)
        )

    def rollback_release(self, release_id: str, operator: str, *, env: str | None = None) -> dict:
        e = self._e(env)
        if not e:
            raise ValueError("rollback_release requires portal_env or env=")
        return releases.rollback_release(self._transport, self._base_urls, e, release_id, operator)

    def release_namespace(
        self,
        app_id: str,
        cluster: str,
        namespace: str,
        release_title: str,
        release_comment: str = "",
        *,
        env: str | None = None,
        released_by: str | None = None,
    ) -> dict:
        return releases.release_namespace(
            self._transport,
            self._base_urls,
            app_id,
            cluster,
            namespace,
            release_title,
            release_comment,
            env=self._e(env),
            released_by=released_by,
        )

    def create_token(self, app_id: str, name: str) -> dict:
        return tokens.create_token(self._transport, self._base_urls, app_id, name)

    def list_tokens(self, app_id: str) -> list[dict]:
        return tokens.list_tokens(self._transport, self._base_urls, app_id)

    def revoke_token(self, app_id: str, token_id: str) -> dict:
        return tokens.revoke_token(self._transport, self._base_urls, app_id, token_id)
