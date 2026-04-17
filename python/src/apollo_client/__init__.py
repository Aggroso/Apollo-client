"""Apollo Config Service + OpenAPI client."""

from __future__ import annotations

from apollo_client.admin.client import ApolloAdminClient
from apollo_client.admin.models import MutationResult
from apollo_client.config import ApolloClientConfig, ApolloOpenAPIConfig
from apollo_client.config_env import from_env, from_env_openapi_required
from apollo_client.errors import (
    ApolloApiError,
    ApolloClientError,
    ApolloTransportError,
    ApolloValidationError,
)
from apollo_client.models import ConfigServiceResponse
from apollo_client.openapi.client import ApolloOpenAPIClient
from apollo_client.raw import configs as _raw_configs
from apollo_client.redaction import redact_sensitive
from apollo_client.runtime import ApolloRuntimeClient
from apollo_client.services import merged_config as _merged_config
from apollo_client.services.feature_flags import parse_feature_flags
from apollo_client.token_provider import StaticTokenProvider
from apollo_client.transport import Transport

__version__ = "0.3.0"

__all__ = [
    "ApolloAdminClient",
    "ApolloApiError",
    "ApolloClient",
    "ApolloClientConfig",
    "ApolloOpenAPIClient",
    "ApolloOpenAPIConfig",
    "ApolloClientError",
    "ApolloRuntimeClient",
    "ApolloTransportError",
    "ApolloValidationError",
    "ConfigServiceResponse",
    "MutationResult",
    "StaticTokenProvider",
    "Transport",
    "fetch_merged",
    "get_config",
    "parse_feature_flags",
    "from_env",
    "from_env_openapi_required",
    "redact_sensitive",
    "__version__",
]

get_config = _raw_configs.get_config
fetch_merged = _merged_config.fetch_merged


class ApolloClient:
    """High-level client using ``ApolloClientConfig`` (transport + app_id + cluster)."""

    def __init__(self, config: ApolloClientConfig) -> None:
        self.config = config
        self._transport = Transport(config)

    @property
    def transport(self) -> Transport:
        return self._transport

    def get_config(self, namespace: str) -> ConfigServiceResponse:
        return _raw_configs.get_config(
            self._transport,
            self.config.app_id,
            self.config.cluster,
            namespace,
        )

    def fetch_merged(self, namespaces: list[str]) -> dict[str, str]:
        return _merged_config.fetch_merged(
            self._transport,
            self.config.app_id,
            self.config.cluster,
            namespaces,
        )

    def close(self) -> None:
        self._transport.close()

    def __enter__(self) -> ApolloClient:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
