"""ApolloRuntimeClient."""

from __future__ import annotations

import httpx
import pytest
import respx

from apollo_client.config import ApolloClientConfig
from apollo_client.runtime import ApolloRuntimeClient


@respx.mock
def test_runtime_get_merge_flags(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = ApolloClientConfig(
        app_id="app",
        cluster="default",
        base_urls=("http://cfg",),
        max_attempts=1,
    )
    respx.get("http://cfg/configs/app/default/application").mock(
        return_value=httpx.Response(
            200,
            json={
                "appId": "app",
                "cluster": "default",
                "namespaceName": "application",
                "configurations": {"f": "true"},
            },
        )
    )
    with ApolloRuntimeClient(c) as rt:
        ns = rt.get_namespace_config("application")
        assert ns.configurations["f"] == "true"
        merged = rt.get_merged_config(["application"])
        assert merged["f"] == "true"
        flags = rt.get_feature_flags("application")
        assert flags["f"] is True
