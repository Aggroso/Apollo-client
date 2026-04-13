"""ApolloClient facade."""

from __future__ import annotations

import httpx
import respx

from apollo_client import ApolloClient, ApolloClientConfig


@respx.mock
def test_client_get_config_and_close() -> None:
    cfg = ApolloClientConfig(
        app_id="app",
        cluster="c",
        base_urls=("http://x",),
        max_attempts=1,
    )
    respx.get("http://x/configs/app/c/ns").mock(
        return_value=httpx.Response(
            200,
            json={
                "appId": "app",
                "cluster": "c",
                "namespaceName": "ns",
                "configurations": {"K": "v"},
            },
        )
    )
    with ApolloClient(cfg) as client:
        r = client.get_config("ns")
        assert r.configurations["K"] == "v"
        assert client.transport._client is not None
    assert client.transport._client is None


@respx.mock
def test_client_fetch_merged() -> None:
    cfg = ApolloClientConfig(app_id="app", cluster="c", base_urls=("http://x",), max_attempts=1)
    body1 = {"appId": "app", "cluster": "c", "namespaceName": "n1", "configurations": {"A": "1"}}
    body2 = {"appId": "app", "cluster": "c", "namespaceName": "n2", "configurations": {"A": "2"}}
    respx.get("http://x/configs/app/c/n1").mock(
        return_value=httpx.Response(200, json=body1),
    )
    respx.get("http://x/configs/app/c/n2").mock(
        return_value=httpx.Response(200, json=body2),
    )
    with ApolloClient(cfg) as client:
        m = client.fetch_merged(["n1", "n2"])
        assert m == {"A": "2"}
