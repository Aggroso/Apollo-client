"""Multi-namespace merge."""

from __future__ import annotations

import httpx
import pytest
import respx

from apollo_client.config import ApolloClientConfig
from apollo_client.errors import ApolloApiError
from apollo_client.services.merged_config import fetch_merged
from apollo_client.transport import Transport


@respx.mock
def test_merge_order_later_wins() -> None:
    cfg = ApolloClientConfig(
        app_id="app",
        cluster="c",
        base_urls=("http://x",),
        max_attempts=1,
    )
    respx.get("http://x/configs/app/c/a").mock(
        return_value=httpx.Response(
            200,
            json={
                "appId": "app",
                "cluster": "c",
                "namespaceName": "a",
                "configurations": {"K": "1", "X": "a"},
            },
        )
    )
    respx.get("http://x/configs/app/c/b").mock(
        return_value=httpx.Response(
            200,
            json={
                "appId": "app",
                "cluster": "c",
                "namespaceName": "b",
                "configurations": {"K": "2", "Y": "b"},
            },
        )
    )
    transport = Transport(cfg)
    merged = fetch_merged(transport, "app", "c", ["a", "b"])
    assert merged == {"K": "2", "X": "a", "Y": "b"}
    transport.close()


@respx.mock
def test_merge_empty_namespaces() -> None:
    cfg = ApolloClientConfig(app_id="a", cluster="b", base_urls=("http://x",), max_attempts=1)
    transport = Transport(cfg)
    assert fetch_merged(transport, "a", "b", []) == {}
    transport.close()


@respx.mock
def test_merge_fail_fast() -> None:
    cfg = ApolloClientConfig(app_id="app", cluster="c", base_urls=("http://x",), max_attempts=1)
    respx.get("http://x/configs/app/c/ok").mock(
        return_value=httpx.Response(
            200,
            json={
                "appId": "app",
                "cluster": "c",
                "namespaceName": "ok",
                "configurations": {"A": "1"},
            },
        )
    )
    respx.get("http://x/configs/app/c/bad").mock(return_value=httpx.Response(500))
    transport = Transport(cfg)
    with pytest.raises(ApolloApiError):
        fetch_merged(transport, "app", "c", ["ok", "bad"])
    transport.close()
