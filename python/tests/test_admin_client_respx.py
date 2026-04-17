"""ApolloAdminClient ensure and reconcile flows."""

from __future__ import annotations

import httpx
import pytest
import respx

from apollo_client.admin.client import ApolloAdminClient
from apollo_client.admin.models import ReconcilePlan
from apollo_client.config import ApolloClientConfig


def _admin_cfg() -> ApolloClientConfig:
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
def test_ensure_app_creates_on_404(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = _admin_cfg()
    respx.get("http://api/openapi/v1/apps/newapp").mock(return_value=httpx.Response(404, text="{}"))
    respx.post("http://api/openapi/v1/apps").mock(
        return_value=httpx.Response(200, json={"ok": True})
    )
    with ApolloAdminClient(c) as admin:
        r = admin.ensure_app("newapp", "New")
    assert r.created is True


@respx.mock
def test_ensure_app_unchanged(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = _admin_cfg()
    respx.get("http://api/openapi/v1/apps/app").mock(
        return_value=httpx.Response(200, json={"appId": "app"})
    )
    with ApolloAdminClient(c) as admin:
        r = admin.ensure_app("app")
    assert r.unchanged is True


@respx.mock
def test_ensure_namespace_create(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = _admin_cfg()
    respx.get(
        "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/nsx"
    ).mock(return_value=httpx.Response(404, text="{}"))
    respx.post(
        "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces"
    ).mock(return_value=httpx.Response(200, json={"created": True}))
    with ApolloAdminClient(c) as admin:
        r = admin.ensure_namespace("app", "default", "nsx")
    assert r.created is True


@respx.mock
def test_dry_run_and_apply(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = _admin_cfg()
    items_url = "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns/items"
    respx.get(items_url).mock(
        return_value=httpx.Response(
            200,
            json={
                "content": [{"key": "a", "value": "1"}, {"key": "old", "value": "x"}],
                "total": 2,
            },
        )
    )
    respx.put(f"{items_url}/a").mock(return_value=httpx.Response(200, json={}))
    respx.post(items_url).mock(return_value=httpx.Response(200, json={}))
    respx.delete(f"{items_url}/old").mock(return_value=httpx.Response(200, text=""))
    rel = "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns/releases"
    respx.post(rel).mock(return_value=httpx.Response(200, json={"id": 99}))

    with ApolloAdminClient(c) as admin:
        plan = admin.dry_run_reconcile("app", "default", "ns", {"a": "2", "b": "3"})
        assert "a" in plan.would_update_items
        assert "b" in plan.would_create_items
        assert "old" in plan.would_delete_items
        r = admin.apply_plan(
            plan,
            "app",
            "default",
            "ns",
            {"a": "2", "b": "3"},
            created_by="u",
            modified_by="u",
            released_by="pub",
        )
    assert r.published_release_id == "99"


@respx.mock
def test_apply_plan_no_publish(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = _admin_cfg()
    items_url = "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns/items"
    respx.get(items_url).mock(
        return_value=httpx.Response(200, json={"content": [], "total": 0})
    )
    respx.post(items_url).mock(return_value=httpx.Response(200, json={}))
    plan = ReconcilePlan(would_create_items=["k"], would_update_items=[], would_delete_items=[])
    with ApolloAdminClient(c) as admin:
        r = admin.apply_plan(
            plan,
            "app",
            "default",
            "ns",
            {"k": "v"},
            publish=False,
            created_by="u",
        )
    assert r.published_release_id is None


@respx.mock
def test_apply_plan_fail_fast_off(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = _admin_cfg()
    items_url = "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns/items"
    respx.get(items_url).mock(
        return_value=httpx.Response(200, json={"content": [], "total": 0})
    )
    respx.post(items_url).mock(return_value=httpx.Response(500, text="{}"))

    plan = ReconcilePlan(would_create_items=["k"], would_update_items=[], would_delete_items=[])
    with ApolloAdminClient(c) as admin:
        r = admin.apply_plan(
            plan,
            "app",
            "default",
            "ns",
            {"k": "v"},
            publish=False,
            fail_fast=False,
            created_by="u",
        )
    assert r.errors


@respx.mock
def test_ensure_namespace_items_no_changes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = _admin_cfg()
    items_url = "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns/items"
    respx.get(items_url).mock(
        return_value=httpx.Response(
            200,
            json={"content": [{"key": "a", "value": "1"}], "total": 1},
        )
    )
    with ApolloAdminClient(c) as admin:
        r = admin.ensure_namespace_items("app", "default", "ns", {"a": "1"}, publish=False)
    assert r.unchanged


@respx.mock
def test_admin_delegates_lock_list_rollback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = _admin_cfg()
    respx.get(
        "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns/lock"
    ).mock(return_value=httpx.Response(200, json={"isLocked": False}))
    respx.get(
        "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns/items"
    ).mock(return_value=httpx.Response(200, json={"content": [], "total": 0}))
    respx.put("http://api/openapi/v1/envs/DEV/releases/r1/rollback").mock(
        return_value=httpx.Response(200, text="")
    )
    with ApolloAdminClient(c) as admin:
        admin.get_namespace_lock("app", "default", "ns")
        admin.list_items_paged("app", "default", "ns")
        admin.rollback_release("r1", "op")


@respx.mock
def test_ensure_app_api_error_not_404(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    c = _admin_cfg()
    respx.get("http://api/openapi/v1/apps/bad").mock(return_value=httpx.Response(500, text="{}"))
    with ApolloAdminClient(c) as admin:
        r = admin.ensure_app("bad")
    assert r.errors


def test_dry_run_requires_env() -> None:
    c = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="t",
        max_attempts=1,
    )
    with ApolloAdminClient(c) as admin:
        with pytest.raises(ValueError, match="portal_env"):
            admin.dry_run_reconcile("a", "c", "ns", {"k": "v"})
