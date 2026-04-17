"""Env-prefixed OpenAPI paths and extended release/item APIs."""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from apollo_client import ApolloClientConfig
from apollo_client.openapi import items, namespaces, releases
from apollo_client.openapi._common import request_json
from apollo_client.openapi.client import ApolloOpenAPIClient
from apollo_client.transport import Transport


def _cfg_env() -> ApolloClientConfig:
    return ApolloClientConfig(
        app_id="app",
        cluster="default",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="tok",
        portal_env="DEV",
        max_attempts=1,
    )


@respx.mock
def test_release_with_env_includes_released_by(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = _cfg_env()
    route = respx.post(
        "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns/releases"
    ).mock(return_value=httpx.Response(200, json={"id": 1}))
    t = Transport(c, portal=True)
    releases.release_namespace(
        t,
        ("http://api",),
        "app",
        "default",
        "ns",
        "t1",
        "c1",
        env="DEV",
        released_by="publisher",
    )
    assert route.called
    body = json.loads(route.calls.last.request.content.decode())
    assert body["releasedBy"] == "publisher"


@respx.mock
def test_rollback_put_empty_body(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = _cfg_env()
    url = "http://api/openapi/v1/envs/DEV/releases/r1/rollback"
    respx.put(url).mock(return_value=httpx.Response(200, text=""))
    t = Transport(c, portal=True)
    out = releases.rollback_release(t, ("http://api",), "DEV", "r1", "op")
    assert out == {}


@respx.mock
def test_get_latest_active_release(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = _cfg_env()
    respx.get(
        "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns/releases/latest"
    ).mock(return_value=httpx.Response(200, json={"name": "n"}))
    t = Transport(c, portal=True)
    r = releases.get_latest_active_release(t, ("http://api",), "app", "default", "ns", env="DEV")
    assert r["name"] == "n"


@respx.mock
def test_list_items_paged(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = _cfg_env()
    page = {"content": [], "page": 0, "size": 50, "total": 0}
    respx.get(
        "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns/items"
    ).mock(return_value=httpx.Response(200, json=page))
    t = Transport(c, portal=True)
    r = items.list_items_paged(t, ("http://api",), "DEV", "app", "default", "ns")
    assert r["total"] == 0


@respx.mock
def test_get_namespace_lock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = _cfg_env()
    respx.get(
        "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns/lock"
    ).mock(return_value=httpx.Response(200, json={"isLocked": False}))
    t = Transport(c, portal=True)
    r = namespaces.get_namespace_lock(t, ("http://api",), "DEV", "app", "default", "ns")
    assert r["isLocked"] is False


@respx.mock
def test_items_env_create_update_delete(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = _cfg_env()
    t = Transport(c, portal=True)
    base = "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns/items"
    respx.post(base).mock(return_value=httpx.Response(200, json={"key": "k"}))
    respx.put(f"{base}/k").mock(return_value=httpx.Response(200, json={}))
    respx.delete(f"{base}/k").mock(return_value=httpx.Response(200, text=""))
    items.create_item(
        t, ("http://api",), "app", "default", "ns", "k", "v", env="DEV", created_by="u"
    )
    items.update_item(
        t,
        ("http://api",),
        "app",
        "default",
        "ns",
        "k",
        "v2",
        env="DEV",
        modified_by="u",
        create_if_not_exists=True,
    )
    items.delete_item(t, ("http://api",), "app", "default", "ns", "k", env="DEV", operator="u")


@respx.mock
def test_get_item_encoded(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = _cfg_env()
    t = Transport(c, portal=True)
    respx.get(
        "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns/items/ENC"
    ).mock(return_value=httpx.Response(200, json={"key": "ENC"}))
    r = items.get_item_by_encoded_key(t, ("http://api",), "DEV", "app", "default", "ns", "ENC")
    assert r["key"] == "ENC"


@respx.mock
def test_create_or_update_env_updates(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = _cfg_env()
    t = Transport(c, portal=True)
    base = "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns/items"
    respx.put(f"{base}/k").mock(return_value=httpx.Response(200, json={"ok": True}))
    r = items.create_or_update_item(
        t, ("http://api",), "app", "default", "ns", "k", "v", env="DEV", created_by="a"
    )
    assert r["ok"] is True


@respx.mock
def test_create_or_update_env_create_on_404(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = _cfg_env()
    t = Transport(c, portal=True)
    base = "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns/items"
    respx.put(f"{base}/k").mock(return_value=httpx.Response(404, text="{}"))
    respx.post(base).mock(return_value=httpx.Response(200, json={"created": True}))
    r = items.create_or_update_item(
        t, ("http://api",), "app", "default", "ns", "k", "v", env="DEV", created_by="a"
    )
    assert r["created"] is True


@respx.mock
def test_openapi_client_legacy_paths_flag(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = ApolloClientConfig(
        app_id="app",
        cluster="default",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="tok",
        portal_env="DEV",
        openapi_use_legacy_paths=True,
        max_attempts=1,
    )
    respx.get("http://api/openapi/v1/apps/app/clusters/default/namespaces/ns").mock(
        return_value=httpx.Response(200, json={})
    )
    with ApolloOpenAPIClient(c) as api:
        api.get_namespace("app", "default", "ns", env=None)


@respx.mock
def test_openapi_client_list_items_lock_rollback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = _cfg_env()
    respx.get(
        "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns/lock"
    ).mock(return_value=httpx.Response(200, json={"isLocked": False}))
    respx.get(
        "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns/items"
    ).mock(return_value=httpx.Response(200, json={"content": [], "total": 0}))
    respx.put("http://api/openapi/v1/envs/DEV/releases/r9/rollback").mock(
        return_value=httpx.Response(200, text="")
    )
    with ApolloOpenAPIClient(c) as api:
        api.get_namespace_lock("app", "default", "ns")
        api.list_items_paged("app", "default", "ns")
        api.rollback_release("r9", "op")


@respx.mock
@respx.mock
def test_release_legacy_without_released_by(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = ApolloClientConfig(
        app_id="app",
        cluster="default",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="tok",
        max_attempts=1,
    )
    route = respx.post(
        "http://api/openapi/v1/apps/app/clusters/default/namespaces/ns/releases"
    ).mock(return_value=httpx.Response(200, json={}))
    t = Transport(c, portal=True)
    releases.release_namespace(
        t, ("http://api",), "app", "default", "ns", "t1", "c1", env=None
    )
    import json as _json

    body = _json.loads(route.calls.last.request.content.decode())
    assert "releasedBy" not in body


@respx.mock
def test_request_json_empty_success(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = ApolloClientConfig(app_id="a", cluster="c", base_urls=("http://api",), max_attempts=1)
    respx.get("http://api/empty").mock(return_value=httpx.Response(200, text="   "))
    t = Transport(c)
    r = request_json(t, ("http://api",), "GET", "/empty", operation="e")
    assert r == {}
