"""Environment-based config builders for Apollo clients."""

from __future__ import annotations

import os

from apollo_client.config import ApolloClientConfig


def _must(name: str) -> str:
    value = os.getenv(name, '').strip()
    if not value:
        raise ValueError(f"missing required environment variable: {name}")
    return value


def from_env(*, require_openapi: bool = False) -> ApolloClientConfig:
    """Build `ApolloClientConfig` from `APOLLO_*` variables."""
    config_url = _must('APOLLO_CONFIG_URL')
    app_id = _must('APOLLO_APP_ID')
    cluster = os.getenv('APOLLO_CLUSTER', 'default').strip() or 'default'
    openapi_url = os.getenv('APOLLO_OPENAPI_URL')
    openapi_url = openapi_url.strip() if openapi_url else None
    token = os.getenv('APOLLO_TOKEN')
    token = token.strip() if token else None
    portal_env = os.getenv('APOLLO_PORTAL_ENV')
    portal_env = portal_env.strip() if portal_env else None

    if require_openapi and not openapi_url:
        raise ValueError('APOLLO_OPENAPI_URL is required for OpenAPI usage')

    return ApolloClientConfig(
        app_id=app_id,
        cluster=cluster,
        base_urls=(config_url,),
        bearer_token=token,
        openapi_base_url=openapi_url,
        openapi_token=token,
        portal_env=portal_env,
    )


def from_env_openapi_required() -> ApolloClientConfig:
    """Build config and require OpenAPI URL to be present."""
    return from_env(require_openapi=True)
