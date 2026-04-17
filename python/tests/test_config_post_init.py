"""Config validation."""

from __future__ import annotations

import pytest

from apollo_client.config import ApolloClientConfig


def test_openapi_max_attempts_invalid() -> None:
    with pytest.raises(ValueError, match="openapi_max_attempts"):
        ApolloClientConfig(
            app_id="a",
            cluster="c",
            base_urls=("http://x",),
            openapi_max_attempts=0,
        )
