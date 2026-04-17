"""Playbook-aligned runtime (Config Service) read surface."""

from __future__ import annotations

from apollo_client.config import ApolloClientConfig
from apollo_client.models import ConfigServiceResponse
from apollo_client.raw import configs as _raw_configs
from apollo_client.services import merged_config as _merged_config
from apollo_client.services.feature_flags import parse_feature_flags
from apollo_client.transport import Transport


class ApolloRuntimeClient:
    """Read-focused client: single namespace, merged namespaces, feature flags."""

    def __init__(self, config: ApolloClientConfig) -> None:
        self.config = config
        self._transport = Transport(config, portal=False)

    @property
    def transport(self) -> Transport:
        return self._transport

    def get_namespace_config(self, namespace: str) -> ConfigServiceResponse:
        """Fetch one namespace from Config Service (playbook: ``get_namespace_config``)."""
        return _raw_configs.get_config(
            self._transport,
            self.config.app_id,
            self.config.cluster,
            namespace,
        )

    def get_merged_config(self, namespaces_in_order: list[str]) -> dict[str, str]:
        """Ordered merge (playbook: ``get_merged_config``)."""
        return _merged_config.fetch_merged(
            self._transport,
            self.config.app_id,
            self.config.cluster,
            namespaces_in_order,
        )

    def get_feature_flags(
        self, namespace: str = "feature-flags"
    ) -> dict[str, bool]:
        """Fetch namespace and parse boolean flags (playbook: ``get_feature_flags``)."""
        resp = self.get_namespace_config(namespace)
        return parse_feature_flags(resp.configurations)

    def close(self) -> None:
        self._transport.close()

    def __enter__(self) -> ApolloRuntimeClient:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
