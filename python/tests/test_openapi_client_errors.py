"""OpenAPI client validation errors."""

from __future__ import annotations

import pytest

from apollo_client.config import ApolloClientConfig
from apollo_client.openapi.client import ApolloOpenAPIClient


def test_list_items_paged_requires_env() -> None:
    c = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="t",
        max_attempts=1,
    )
    with ApolloOpenAPIClient(c) as api:
        with pytest.raises(ValueError, match="portal_env"):
            api.list_items_paged("a", "c", "ns")


def test_rollback_requires_env() -> None:
    c = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="t",
        max_attempts=1,
    )
    with ApolloOpenAPIClient(c) as api:
        with pytest.raises(ValueError, match="portal_env"):
            api.rollback_release("r1", "op")


def test_get_namespace_lock_requires_env() -> None:
    c = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="t",
        max_attempts=1,
    )
    with ApolloOpenAPIClient(c) as api:
        with pytest.raises(ValueError, match="portal_env"):
            api.get_namespace_lock("a", "c", "ns")
