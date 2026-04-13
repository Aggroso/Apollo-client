"""Shared pytest fixtures."""

from __future__ import annotations

import pytest

from apollo_client.config import ApolloClientConfig


@pytest.fixture
def minimal_config() -> ApolloClientConfig:
    return ApolloClientConfig(
        app_id="myapp",
        cluster="default",
        base_urls=("http://config.example",),
        max_attempts=2,
        retry_backoff_base_s=0.01,
        retry_backoff_max_s=0.02,
    )
