"""Packaging and public exports."""

from __future__ import annotations

import apollo_client


def test_version() -> None:
    assert apollo_client.__version__ == "0.3.0"


def test_public_exports() -> None:
    assert apollo_client.ApolloClient is not None
    assert apollo_client.ApolloClientConfig is not None
    assert apollo_client.Transport is not None
    assert apollo_client.ConfigServiceResponse is not None
    assert apollo_client.ApolloClientError is not None
    assert callable(apollo_client.get_config)
    assert callable(apollo_client.fetch_merged)


def test_openapi_exports() -> None:
    assert apollo_client.ApolloOpenAPIClient is not None
    assert apollo_client.ApolloRuntimeClient is not None
    assert apollo_client.ApolloAdminClient is not None
    assert apollo_client.MutationResult is not None
    assert apollo_client.StaticTokenProvider is not None
    assert callable(apollo_client.from_env)
