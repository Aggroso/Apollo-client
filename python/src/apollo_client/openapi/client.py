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
        self._transport = Transport(config)
        self._base_urls = (config.openapi_base_url,)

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
        self, app_id: str, cluster: str, namespace: str, namespace_type: str = "properties"
    ) -> dict:
        return namespaces.create_namespace(
            self._transport, self._base_urls, app_id, cluster, namespace, namespace_type
        )

    def get_namespace(self, app_id: str, cluster: str, namespace: str) -> dict:
        return namespaces.get_namespace(
            self._transport, self._base_urls, app_id, cluster, namespace
        )

    def list_namespaces(self, app_id: str, cluster: str) -> list[dict]:
        return namespaces.list_namespaces(self._transport, self._base_urls, app_id, cluster)

    def delete_namespace(self, app_id: str, cluster: str, namespace: str) -> dict:
        return namespaces.delete_namespace(
            self._transport, self._base_urls, app_id, cluster, namespace
        )

    def get_item(self, app_id: str, cluster: str, namespace: str, key: str) -> dict:
        return items.get_item(self._transport, self._base_urls, app_id, cluster, namespace, key)

    def create_item(self, app_id: str, cluster: str, namespace: str, key: str, value: str) -> dict:
        return items.create_item(
            self._transport, self._base_urls, app_id, cluster, namespace, key, value
        )

    def update_item(self, app_id: str, cluster: str, namespace: str, key: str, value: str) -> dict:
        return items.update_item(
            self._transport, self._base_urls, app_id, cluster, namespace, key, value
        )

    def delete_item(self, app_id: str, cluster: str, namespace: str, key: str) -> dict:
        return items.delete_item(self._transport, self._base_urls, app_id, cluster, namespace, key)

    def create_or_update_item(
        self, app_id: str, cluster: str, namespace: str, key: str, value: str
    ) -> dict:
        return items.create_or_update_item(
            self._transport, self._base_urls, app_id, cluster, namespace, key, value
        )

    def release_namespace(
        self,
        app_id: str,
        cluster: str,
        namespace: str,
        release_title: str,
        release_comment: str = "",
    ) -> dict:
        return releases.release_namespace(
            self._transport,
            self._base_urls,
            app_id,
            cluster,
            namespace,
            release_title,
            release_comment,
        )

    def create_token(self, app_id: str, name: str) -> dict:
        return tokens.create_token(self._transport, self._base_urls, app_id, name)

    def list_tokens(self, app_id: str) -> list[dict]:
        return tokens.list_tokens(self._transport, self._base_urls, app_id)

    def revoke_token(self, app_id: str, token_id: str) -> dict:
        return tokens.revoke_token(self._transport, self._base_urls, app_id, token_id)
