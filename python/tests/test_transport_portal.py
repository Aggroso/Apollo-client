"""Portal transport: auth variants, metrics, correlation."""

from __future__ import annotations

import httpx
import pytest
import respx

from apollo_client.config import ApolloClientConfig
from apollo_client.token_provider import StaticTokenProvider
from apollo_client.transport import Transport


@respx.mock
def test_portal_uses_openapi_token_bearer(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    cfg = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="portal-only",
        max_attempts=1,
    )
    route = respx.get("http://api/p").mock(return_value=httpx.Response(200, json={}))
    t = Transport(cfg, portal=True)
    t.get_path("/p", operation="t")
    assert route.calls.last.request.headers["Authorization"] == "Bearer portal-only"
    t.close()


@respx.mock
def test_portal_raw_authorization(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    cfg = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="rawtok",
        openapi_authorization_bearer=False,
        max_attempts=1,
    )
    route = respx.get("http://api/p").mock(return_value=httpx.Response(200, json={}))
    t = Transport(cfg, portal=True)
    t.get_path("/p", operation="t")
    assert route.calls.last.request.headers["Authorization"] == "rawtok"
    t.close()


@respx.mock
def test_portal_token_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    cfg = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        token_provider=StaticTokenProvider(portal="from-prov"),
        max_attempts=1,
    )
    route = respx.get("http://api/p").mock(return_value=httpx.Response(200, json={}))
    t = Transport(cfg, portal=True)
    t.get_path("/p", operation="t")
    assert route.calls.last.request.headers["Authorization"] == "Bearer from-prov"
    t.close()


@respx.mock
def test_config_service_token_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    cfg = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        token_provider=StaticTokenProvider(config_service="cs"),
        max_attempts=1,
    )
    route = respx.get("http://cfg/p").mock(return_value=httpx.Response(200, json={}))
    t = Transport(cfg, portal=False)
    t.get_path("/p", operation="t")
    assert route.calls.last.request.headers["Authorization"] == "Bearer cs"
    t.close()


@respx.mock
def test_correlation_header(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    cfg = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        correlation_header_name="X-Req-Id",
        correlation_id_supplier=lambda: "abc",
        max_attempts=1,
    )
    route = respx.get("http://cfg/p").mock(return_value=httpx.Response(200, json={}))
    t = Transport(cfg)
    t.get_path("/p", operation="t")
    assert route.calls.last.request.headers["X-Req-Id"] == "abc"
    t.close()


@respx.mock
def test_metrics_hook(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    hits: list[tuple] = []

    def hook(op: str, elapsed: float, ok: bool, code: int | None) -> None:
        hits.append((op, ok, code))

    cfg = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        metrics_hook=hook,
        max_attempts=1,
    )
    respx.get("http://cfg/p").mock(return_value=httpx.Response(200, json={}))
    t = Transport(cfg)
    t.get_path("/p", operation="myop")
    t.close()
    assert hits == [("myop", True, 200)]


@respx.mock
def test_metrics_hook_on_transport_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    hits: list[tuple] = []

    def hook(op: str, elapsed: float, ok: bool, code: int | None) -> None:
        hits.append((ok, code))

    cfg = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        metrics_hook=hook,
        max_attempts=1,
    )
    respx.get("http://cfg/p").mock(side_effect=httpx.ConnectError("down"))
    t = Transport(cfg)
    with pytest.raises(Exception):
        t.get_path("/p", operation="x")
    t.close()
    assert hits == [(False, None)]


@respx.mock
@respx.mock
def test_metrics_hook_on_non_success(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    hits: list[tuple] = []

    def hook(op: str, elapsed: float, ok: bool, code: int | None) -> None:
        hits.append((ok, code))

    cfg = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        metrics_hook=hook,
        max_attempts=1,
    )
    respx.get("http://cfg/p").mock(return_value=httpx.Response(404, text="{}"))
    t = Transport(cfg)
    r = t.get_path("/p", operation="x")
    t.close()
    assert r.status_code == 404
    assert hits == [(False, 404)]


@respx.mock
def test_openapi_timeout_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    cfg = ApolloClientConfig(
        app_id="a",
        cluster="c",
        base_urls=("http://cfg",),
        openapi_base_url="http://api",
        openapi_token="t",
        timeout_connect_s=1.0,
        openapi_timeout_connect_s=9.0,
        openapi_timeout_read_s=8.0,
        openapi_timeout_total_s=7.0,
        openapi_max_attempts=2,
        openapi_retry_backoff_base_s=0.01,
        openapi_retry_backoff_max_s=0.02,
        max_attempts=1,
    )
    respx.get("http://api/p").mock(return_value=httpx.Response(200, json={}))
    t = Transport(cfg, portal=True)
    t.get_path("/p", operation="t")
    t.close()
