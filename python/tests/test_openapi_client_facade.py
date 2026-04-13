"""OpenAPI client facade methods."""

from __future__ import annotations

import httpx
import pytest
import respx

from apollo_client import ApolloClientConfig
from apollo_client.openapi.client import ApolloOpenAPIClient


def _cfg() -> ApolloClientConfig:
    return ApolloClientConfig(
        app_id="app",
        cluster="default",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="tok",
        max_attempts=1,
    )


def test_openapi_client_requires_base() -> None:
    cfg = ApolloClientConfig(app_id="a", cluster="d", base_urls=("http://cfg",))
    with pytest.raises(ValueError):
        ApolloOpenAPIClient(cfg)


@respx.mock
def test_openapi_client_crud_paths() -> None:
    c = _cfg()
    respx.post("http://api/openapi/v1/apps").mock(return_value=httpx.Response(200, json={"id": 1}))
    respx.get("http://api/openapi/v1/apps/app").mock(
        return_value=httpx.Response(200, json={"appId": "app"})
    )
    respx.get("http://api/openapi/v1/apps").mock(return_value=httpx.Response(200, json=[]))
    respx.delete("http://api/openapi/v1/apps/app").mock(return_value=httpx.Response(200, json={}))
    with ApolloOpenAPIClient(c) as api:
        assert api.create_app("app")["id"] == 1
        assert api.get_app("app")["appId"] == "app"
        assert api.list_apps() == []
        assert api.delete_app("app") == {}


@respx.mock
def test_openapi_other_resources() -> None:
    c = _cfg()
    # clusters
    respx.post("http://api/openapi/v1/apps/app/clusters").mock(
        return_value=httpx.Response(200, json={})
    )
    respx.get("http://api/openapi/v1/apps/app/clusters/default").mock(
        return_value=httpx.Response(200, json={})
    )
    respx.get("http://api/openapi/v1/apps/app/clusters").mock(
        return_value=httpx.Response(200, json=[])
    )
    respx.delete("http://api/openapi/v1/apps/app/clusters/default").mock(
        return_value=httpx.Response(200, json={})
    )
    # namespaces
    respx.post("http://api/openapi/v1/apps/app/clusters/default/namespaces").mock(
        return_value=httpx.Response(200, json={})
    )
    respx.get("http://api/openapi/v1/apps/app/clusters/default/namespaces/ns").mock(
        return_value=httpx.Response(200, json={})
    )
    respx.get("http://api/openapi/v1/apps/app/clusters/default/namespaces").mock(
        return_value=httpx.Response(200, json=[])
    )
    respx.delete("http://api/openapi/v1/apps/app/clusters/default/namespaces/ns").mock(
        return_value=httpx.Response(200, json={})
    )
    # items
    base = "http://api/openapi/v1/apps/app/clusters/default/namespaces/ns/items"
    respx.get(base + "/k").mock(return_value=httpx.Response(200, json={}))
    respx.post(base).mock(return_value=httpx.Response(200, json={}))
    respx.put(base + "/k").mock(return_value=httpx.Response(200, json={}))
    respx.delete(base + "/k").mock(return_value=httpx.Response(200, json={}))
    # release
    rel = "http://api/openapi/v1/apps/app/clusters/default/namespaces/ns/releases"
    respx.post(rel).mock(return_value=httpx.Response(200, json={}))
    # tokens
    tok = "http://api/openapi/v1/apps/app/tokens"
    respx.post(tok).mock(return_value=httpx.Response(200, json={}))
    respx.get(tok).mock(return_value=httpx.Response(200, json=[]))
    respx.delete(tok + "/t1").mock(return_value=httpx.Response(200, json={}))

    with ApolloOpenAPIClient(c) as api:
        api.create_cluster("app", "default")
        api.get_cluster("app", "default")
        api.list_clusters("app")
        api.delete_cluster("app", "default")
        api.create_namespace("app", "default", "ns")
        api.get_namespace("app", "default", "ns")
        api.list_namespaces("app", "default")
        api.delete_namespace("app", "default", "ns")
        api.get_item("app", "default", "ns", "k")
        api.create_item("app", "default", "ns", "k", "v")
        api.update_item("app", "default", "ns", "k", "v")
        api.delete_item("app", "default", "ns", "k")
        api.create_or_update_item("app", "default", "ns", "k", "v")
        api.release_namespace("app", "default", "ns", "r")
        api.create_token("app", "name")
        api.list_tokens("app")
        api.revoke_token("app", "t1")


@respx.mock
def test_openapi_error_mapping() -> None:
    c = _cfg()
    respx.get("http://api/openapi/v1/apps/app").mock(
        return_value=httpx.Response(404, text='{"token":"x"}')
    )
    with ApolloOpenAPIClient(c) as api:
        with pytest.raises(Exception):
            api.get_app("app")


@respx.mock
def test_openapi_common_helpers_and_validation() -> None:
    from apollo_client.errors import ApolloValidationError
    from apollo_client.openapi._common import ensure_dict, ensure_list, request_json
    from apollo_client.transport import Transport

    c = _cfg()
    t = Transport(c)
    base = ("http://api",)

    # invalid JSON
    respx.get("http://api/openapi/v1/bad-json").mock(return_value=httpx.Response(200, text="x"))
    with pytest.raises(ApolloValidationError):
        request_json(t, base, "GET", "/openapi/v1/bad-json", operation="bad_json")

    # invalid top-level JSON type
    respx.get("http://api/openapi/v1/bad-type").mock(return_value=httpx.Response(200, json=1))
    with pytest.raises(ApolloValidationError):
        request_json(t, base, "GET", "/openapi/v1/bad-type", operation="bad_type")

    with pytest.raises(ApolloValidationError):
        ensure_dict([])
    assert ensure_list({"k": "v"}) == [{"k": "v"}]
    with pytest.raises(ApolloValidationError):
        ensure_list(1)

    t.close()


@respx.mock
def test_create_or_update_item_fallback_to_create() -> None:
    c = _cfg()
    put_route = respx.put(
        "http://api/openapi/v1/apps/app/clusters/default/namespaces/ns/items/k"
    ).mock(return_value=httpx.Response(404, text='{"message":"not found"}'))
    post_route = respx.post(
        "http://api/openapi/v1/apps/app/clusters/default/namespaces/ns/items"
    ).mock(return_value=httpx.Response(200, json={"ok": True}))

    with ApolloOpenAPIClient(c) as api:
        result = api.create_or_update_item("app", "default", "ns", "k", "v")
        assert result["ok"] is True

    assert put_route.called
    assert post_route.called
