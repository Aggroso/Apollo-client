"""Branch coverage for remaining gaps."""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from apollo_client.admin.client import ApolloAdminClient, _require_env
from apollo_client.admin.models import ReconcilePlan
from apollo_client.cli import _load_config, main
from apollo_client.config import ApolloClientConfig
from apollo_client.errors import ApolloApiError
from apollo_client.openapi import items
from apollo_client.openapi.client import ApolloOpenAPIClient
from apollo_client.runtime import ApolloRuntimeClient
from apollo_client.transport import Transport


@respx.mock
def test_openapi_client_legacy_with_explicit_env_override(monkeypatch: pytest.MonkeyPatch) -> None:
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
    respx.get(
        "http://api/openapi/v1/envs/UAT/apps/app/clusters/default/namespaces/ns"
    ).mock(return_value=httpx.Response(200, json={}))
    with ApolloOpenAPIClient(c) as api:
        api.get_namespace("app", "default", "ns", env="UAT")


def test_require_env_helper() -> None:
    with pytest.raises(ValueError, match="portal_env"):
        _require_env(
            ApolloClientConfig(
                app_id="a",
                cluster="c",
                base_urls=("http://x",),
                openapi_base_url="http://api",
                openapi_token="t",
                portal_env=None,
                max_attempts=1,
            )
        )


def test_load_config_without_openapi_url_optional(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APOLLO_CONFIG_URL", "http://cfg")
    monkeypatch.setenv("APOLLO_APP_ID", "a")
    monkeypatch.delenv("APOLLO_OPENAPI_URL", raising=False)
    cfg = _load_config(require_openapi=False)
    assert cfg.openapi_base_url is None


@respx.mock
def test_transport_failover_second_base(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    cfg = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://bad", "http://good"),
        max_attempts=1,
    )
    respx.get("http://bad/p").mock(side_effect=httpx.ConnectError("nope"))
    respx.get("http://good/p").mock(return_value=httpx.Response(200, json={}))
    t = Transport(cfg)
    r = t.get_path("/p", operation="t")
    assert r.status_code == 200
    t.close()


@respx.mock
def test_portal_backoff_on_retryable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    cfg = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="t",
        openapi_max_attempts=2,
        openapi_retry_backoff_base_s=0.01,
        openapi_retry_backoff_max_s=0.02,
        max_attempts=1,
    )
    respx.get("http://api/p").mock(
        side_effect=[httpx.Response(503), httpx.Response(200, json={})]
    )
    t = Transport(cfg, portal=True)
    t.get_path("/p", operation="t")
    t.close()


@respx.mock
def test_get_latest_release_legacy(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = ApolloClientConfig(
        app_id="app",
        cluster="default",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="tok",
        max_attempts=1,
    )
    respx.get(
        "http://api/openapi/v1/apps/app/clusters/default/namespaces/ns/releases/latest"
    ).mock(return_value=httpx.Response(200, json={"name": "legacy"}))
    with ApolloOpenAPIClient(c) as api:
        r = api.get_latest_active_release("app", "default", "ns")
    assert r["name"] == "legacy"


@respx.mock
def test_openapi_legacy_paths_ignore_portal_env(monkeypatch: pytest.MonkeyPatch) -> None:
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
        api.get_namespace("app", "default", "ns")


@respx.mock
def test_items_create_and_update_with_comment_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="t",
        max_attempts=1,
    )
    t = Transport(c, portal=True)
    base = "http://api/openapi/v1/envs/DEV/apps/a/clusters/c/namespaces/ns/items"
    respx.post(base).mock(return_value=httpx.Response(200, json={}))
    respx.put(f"{base}/k").mock(return_value=httpx.Response(200, json={}))
    items.create_item(
        t, ("http://api",), "a", "c", "ns", "k", "v", env="DEV", created_by="u", comment="c1"
    )
    items.update_item(
        t,
        ("http://api",),
        "a",
        "c",
        "ns",
        "k",
        "v2",
        env="DEV",
        modified_by="u",
        comment="c2",
        create_if_not_exists=False,
    )


@respx.mock
def test_create_or_update_re_raises_non_404(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="t",
        max_attempts=1,
    )
    t = Transport(c, portal=True)
    base = "http://api/openapi/v1/envs/DEV/apps/a/clusters/c/namespaces/ns/items"
    respx.put(f"{base}/k").mock(return_value=httpx.Response(403, text="{}"))
    with pytest.raises(ApolloApiError):
        items.create_or_update_item(
            t, ("http://api",), "a", "c", "ns", "k", "v", env="DEV", created_by="u"
        )


def test_admin_client_requires_openapi_url() -> None:
    with pytest.raises(ValueError, match="openapi_base_url"):
        ApolloAdminClient(
            ApolloClientConfig(app_id="a", cluster="c", base_urls=("http://cfg",), max_attempts=1)
        )


@respx.mock
def test_ensure_namespace_unchanged(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = ApolloClientConfig(
        app_id="app",
        cluster="default",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="tok",
        portal_env="DEV",
        max_attempts=1,
    )
    respx.get(
        "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns"
    ).mock(return_value=httpx.Response(200, json={}))
    with ApolloAdminClient(c) as admin:
        r = admin.ensure_namespace("app", "default", "ns")
    assert r.unchanged


@respx.mock
def test_ensure_namespace_get_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = ApolloClientConfig(
        app_id="app",
        cluster="default",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="tok",
        portal_env="DEV",
        max_attempts=1,
    )
    respx.get(
        "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns"
    ).mock(return_value=httpx.Response(500, text="{}"))
    with ApolloAdminClient(c) as admin:
        r = admin.ensure_namespace("app", "default", "ns")
    assert r.errors


@respx.mock
def test_list_items_two_pages(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = ApolloClientConfig(
        app_id="app",
        cluster="default",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="tok",
        portal_env="DEV",
        max_attempts=1,
    )
    items_url = "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns/items"
    respx.get(items_url).mock(
        side_effect=[
            httpx.Response(
                200,
                json={
                    "content": [{"key": "a", "value": "1"}],
                    "page": 0,
                    "size": 50,
                    "total": 60,
                },
            ),
            httpx.Response(
                200,
                json={
                    "content": [{"key": "b", "value": "2"}],
                    "page": 1,
                    "size": 50,
                    "total": 60,
                },
            ),
        ]
    )
    with ApolloAdminClient(c) as admin:
        m = admin._list_all_items("DEV", "app", "default", "ns")
    assert m["a"] == "1" and m["b"] == "2"


@respx.mock
def test_cli_ensure_namespace(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    monkeypatch.setenv("APOLLO_CONFIG_URL", "http://cfg")
    monkeypatch.setenv("APOLLO_APP_ID", "app")
    monkeypatch.setenv("APOLLO_OPENAPI_URL", "http://api")
    monkeypatch.setenv("APOLLO_TOKEN", "tok")
    monkeypatch.setenv("APOLLO_PORTAL_ENV", "DEV")
    respx.get(
        "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns2"
    ).mock(return_value=httpx.Response(200, json={}))
    assert main(["ensure-namespace", "app", "default", "ns2"]) == 0


@respx.mock
def test_cli_sync_apply(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    monkeypatch.setenv("APOLLO_CONFIG_URL", "http://cfg")
    monkeypatch.setenv("APOLLO_APP_ID", "app")
    monkeypatch.setenv("APOLLO_OPENAPI_URL", "http://api")
    monkeypatch.setenv("APOLLO_TOKEN", "tok")
    monkeypatch.setenv("APOLLO_PORTAL_ENV", "DEV")
    p = tmp_path / "d.json"
    p.write_text(json.dumps({"x": "1"}), encoding="utf-8")
    items_url = "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns/items"
    respx.get(items_url).mock(
        return_value=httpx.Response(200, json={"content": [], "total": 0})
    )
    respx.post(items_url).mock(return_value=httpx.Response(200, json={}))
    rel = "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns/releases"
    respx.post(rel).mock(return_value=httpx.Response(200, json={"id": 1}))
    assert main(["sync-items", "app", "default", "ns", str(p)]) == 0


@respx.mock
def test_list_all_items_skips_non_dict_rows(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = ApolloClientConfig(
        app_id="app",
        cluster="default",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="tok",
        portal_env="DEV",
        max_attempts=1,
    )
    items_url = "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns/items"
    respx.get(items_url).mock(
        return_value=httpx.Response(
            200,
            json={
                "content": [1, {"key": "a", "value": "1"}, {"key": "only"}],
                "total": 3,
            },
        )
    )
    with ApolloAdminClient(c) as admin:
        m = admin._list_all_items("DEV", "app", "default", "ns")
    assert m == {"a": "1"}


def test_apply_plan_requires_env() -> None:
    c = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="t",
        max_attempts=1,
    )
    plan = ReconcilePlan(would_create_items=["k"], would_update_items=[], would_delete_items=[])
    with ApolloAdminClient(c) as admin:
        with pytest.raises(ValueError, match="portal_env"):
            admin.apply_plan(plan, "a", "c", "ns", {"k": "v"})


@respx.mock
def test_apply_plan_delete_fail_fast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="t",
        portal_env="DEV",
        max_attempts=1,
    )
    base = "http://api/openapi/v1/envs/DEV/apps/a/clusters/c/namespaces/ns/items"
    respx.delete(f"{base}/old").mock(return_value=httpx.Response(500, text="{}"))
    plan = ReconcilePlan(would_create_items=[], would_update_items=[], would_delete_items=["old"])
    with ApolloAdminClient(c) as admin:
        r = admin.apply_plan(plan, "a", "c", "ns", {}, publish=False)
    assert r.errors


@respx.mock
def test_apply_plan_release_without_id(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="t",
        portal_env="DEV",
        max_attempts=1,
    )
    base = "http://api/openapi/v1/envs/DEV/apps/a/clusters/c/namespaces/ns/items"
    respx.post(base).mock(return_value=httpx.Response(200, json={}))
    rel = "http://api/openapi/v1/envs/DEV/apps/a/clusters/c/namespaces/ns/releases"
    respx.post(rel).mock(return_value=httpx.Response(200, json={"noId": True}))
    plan = ReconcilePlan(would_create_items=["k"], would_update_items=[], would_delete_items=[])
    with ApolloAdminClient(c) as admin:
        r = admin.apply_plan(plan, "a", "c", "ns", {"k": "v"}, created_by="u")
    assert r.published_release_id is None


@respx.mock
def test_get_latest_admin_without_portal_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = ApolloClientConfig(
        app_id="app",
        cluster="default",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="tok",
        max_attempts=1,
    )
    respx.get(
        "http://api/openapi/v1/apps/app/clusters/default/namespaces/ns/releases/latest"
    ).mock(return_value=httpx.Response(200, json={"name": "x"}))
    with ApolloAdminClient(c) as admin:
        r = admin.get_latest_active_release("app", "default", "ns")
    assert r["name"] == "x"


@respx.mock
def test_transport_non_protocol_token_provider_ignored(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)

    class Dummy:
        pass

    cfg = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="fallback",
        token_provider=Dummy(),
        max_attempts=1,
    )
    respx.get("http://api/p").mock(return_value=httpx.Response(200, json={}))
    t = Transport(cfg, portal=True)
    t.get_path("/p", operation="t")
    t.close()


@respx.mock
def test_apply_plan_update_fail_fast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="t",
        portal_env="DEV",
        max_attempts=1,
    )
    base = "http://api/openapi/v1/envs/DEV/apps/a/clusters/c/namespaces/ns/items"
    respx.put(f"{base}/k").mock(return_value=httpx.Response(500, text="{}"))
    plan = ReconcilePlan(would_create_items=[], would_update_items=["k"], would_delete_items=[])
    with ApolloAdminClient(c) as admin:
        r = admin.apply_plan(plan, "a", "c", "ns", {"k": "v"}, publish=False, created_by="u")
    assert r.errors


@respx.mock
def test_apply_plan_create_fail_fast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="t",
        portal_env="DEV",
        max_attempts=1,
    )
    base = "http://api/openapi/v1/envs/DEV/apps/a/clusters/c/namespaces/ns/items"
    respx.post(base).mock(return_value=httpx.Response(500, text="{}"))
    plan = ReconcilePlan(would_create_items=["k"], would_update_items=[], would_delete_items=[])
    with ApolloAdminClient(c) as admin:
        r = admin.apply_plan(plan, "a", "c", "ns", {"k": "v"}, publish=False, created_by="u")
    assert r.errors


def test_runtime_transport_property() -> None:
    c = ApolloClientConfig(app_id="a", cluster="c", base_urls=("http://x",), max_attempts=1)
    rt = ApolloRuntimeClient(c)
    assert rt.transport is not None
    rt.close()


@respx.mock
def test_openapi_client_explicit_env_overrides_portal_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Non-legacy routing: truthy ``env=`` must hit ``_e`` return path (explicit env)."""
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = ApolloClientConfig(
        app_id="app",
        cluster="default",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="tok",
        portal_env="DEV",
        openapi_use_legacy_paths=False,
        max_attempts=1,
    )
    respx.get(
        "http://api/openapi/v1/envs/UAT/apps/app/clusters/default/namespaces/ns"
    ).mock(return_value=httpx.Response(200, json={}))
    with ApolloOpenAPIClient(c) as api:
        api.get_namespace("app", "default", "ns", env="UAT")


@respx.mock
def test_openapi_client_env_empty_string_uses_portal_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = ApolloClientConfig(
        app_id="app",
        cluster="default",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="tok",
        portal_env="DEV",
        max_attempts=1,
    )
    respx.get(
        "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns"
    ).mock(return_value=httpx.Response(200, json={}))
    with ApolloOpenAPIClient(c) as api:
        api.get_namespace("app", "default", "ns", env="")


@respx.mock
def test_portal_transport_without_any_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    cfg = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        max_attempts=1,
    )
    route = respx.get("http://api/p").mock(return_value=httpx.Response(200, json={}))
    t = Transport(cfg, portal=True)
    t.get_path("/p", operation="t")
    assert "Authorization" not in route.calls.last.request.headers
    t.close()


@respx.mock
def test_transport_merges_extra_headers(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    cfg = ApolloClientConfig(app_id="a", cluster="c", base_urls=("http://cfg",), max_attempts=1)
    route = respx.get("http://cfg/p").mock(return_value=httpx.Response(200, json={}))
    t = Transport(cfg)
    t.request_path("GET", "/p", operation="t", headers={"X-Extra": "1"})
    assert route.calls.last.request.headers["X-Extra"] == "1"
    t.close()


@respx.mock
def test_apply_plan_continue_after_delete_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="t",
        portal_env="DEV",
        max_attempts=1,
    )
    base = "http://api/openapi/v1/envs/DEV/apps/a/clusters/c/namespaces/ns/items"
    respx.delete(f"{base}/gone").mock(return_value=httpx.Response(500, text="{}"))
    plan = ReconcilePlan(
        would_create_items=[],
        would_update_items=[],
        would_delete_items=["gone"],
    )
    with ApolloAdminClient(c) as admin:
        r = admin.apply_plan(plan, "a", "c", "ns", {}, publish=False, fail_fast=False)
    assert len(r.errors) >= 1
    assert any(m.key == "gone" for m in r.per_key)


@respx.mock
def test_apply_plan_continue_after_update_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="t",
        portal_env="DEV",
        max_attempts=1,
    )
    base = "http://api/openapi/v1/envs/DEV/apps/a/clusters/c/namespaces/ns/items"
    respx.put(f"{base}/bad").mock(return_value=httpx.Response(500, text="{}"))
    respx.delete(f"{base}/old").mock(return_value=httpx.Response(200, text=""))
    plan = ReconcilePlan(
        would_create_items=[],
        would_update_items=["bad"],
        would_delete_items=["old"],
    )
    with ApolloAdminClient(c) as admin:
        r = admin.apply_plan(plan, "a", "c", "ns", {"bad": "v"}, publish=False, fail_fast=False)
    assert len(r.errors) >= 1
    assert any(m.key == "old" for m in r.per_key)


def test_cli_run_exits(monkeypatch: pytest.MonkeyPatch) -> None:
    import apollo_client.cli as cli_mod

    monkeypatch.setattr(cli_mod, "main", lambda argv=None: 0)
    with pytest.raises(SystemExit) as ei:
        cli_mod.run()
    assert ei.value.code == 0
