"""ApolloClientConfig validation."""

from __future__ import annotations

import pytest

from apollo_client.config import ApolloClientConfig


def test_max_attempts_rejects_zero() -> None:
    with pytest.raises(ValueError, match="max_attempts"):
        ApolloClientConfig(
            app_id="a",
            cluster="b",
            base_urls=("http://x",),
            max_attempts=0,
        )

