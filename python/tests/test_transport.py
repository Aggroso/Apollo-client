"""Transport: retries, failover, timeouts."""

from __future__ import annotations

import httpx
import pytest
import respx

from apollo_client.config import ApolloClientConfig
from apollo_client.errors import ApolloTransportError
from apollo_client.transport import Transport


def test_no_base_urls_raises() -> None:
    cfg = ApolloClientConfig(app_id="a", cluster="b", base_urls=())
    transport = Transport(cfg)
    with pytest.raises(ApolloTransportError, match="no base_urls"):
        transport.get_path("/p")


@respx.mock
def test_success_200(minimal_config: ApolloClientConfig, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    respx.get("http://config.example/p").mock(return_value=httpx.Response(200, json={"ok": True}))
    transport = Transport(minimal_config)
    r = transport.get_path("/p")
    assert r.status_code == 200
    transport.close()


@respx.mock
def test_transport_error_retry_then_success(
    minimal_config: ApolloClientConfig, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    cfg = ApolloClientConfig(
        app_id=minimal_config.app_id,
        cluster=minimal_config.cluster,
        base_urls=minimal_config.base_urls,
        max_attempts=2,
        retry_backoff_base_s=0.01,
        retry_backoff_max_s=0.02,
    )
    respx.get("http://config.example/p").mock(
        side_effect=[httpx.ConnectError("nope"), httpx.Response(200, json={})]
    )
    transport = Transport(cfg)
    r = transport.get_path("/p")
    assert r.status_code == 200
    transport.close()


@respx.mock
def test_retry_503_then_success(
    minimal_config: ApolloClientConfig, monkeypatch: pytest.MonkeyPatch
) -> None:
    sleeps: list[float] = []
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda s: sleeps.append(s))
    route = respx.get("http://config.example/p").mock(
        side_effect=[
            httpx.Response(503),
            httpx.Response(200, text="{}"),
        ]
    )
    transport = Transport(minimal_config)
    r = transport.get_path("/p")
    assert r.status_code == 200
    assert route.call_count == 2
    assert len(sleeps) >= 1
    transport.close()


@respx.mock
def test_no_retry_on_401(
    minimal_config: ApolloClientConfig,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    route = respx.get("http://config.example/p").mock(return_value=httpx.Response(401))
    transport = Transport(minimal_config)
    r = transport.get_path("/p")
    assert r.status_code == 401
    assert route.call_count == 1
    transport.close()


@respx.mock
def test_500_not_retried(
    minimal_config: ApolloClientConfig,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    route = respx.get("http://config.example/p").mock(return_value=httpx.Response(500))
    transport = Transport(minimal_config)
    r = transport.get_path("/p")
    assert r.status_code == 500
    assert route.call_count == 1
    transport.close()


@respx.mock
def test_path_without_leading_slash(minimal_config: ApolloClientConfig) -> None:
    respx.get("http://config.example/sub").mock(return_value=httpx.Response(200, json={}))
    transport = Transport(minimal_config)
    transport.get_path("sub")
    transport.close()


@respx.mock
def test_404_returned_immediately(
    minimal_config: ApolloClientConfig, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    route = respx.get("http://config.example/p").mock(return_value=httpx.Response(404))
    transport = Transport(minimal_config)
    r = transport.get_path("/p")
    assert r.status_code == 404
    assert route.call_count == 1
    transport.close()


@respx.mock
def test_exhaust_retryable_returns_last_response(
    minimal_config: ApolloClientConfig, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    route = respx.get("http://config.example/p").mock(return_value=httpx.Response(503))
    transport = Transport(minimal_config)
    r = transport.get_path("/p")
    assert r.status_code == 503
    assert route.call_count == minimal_config.max_attempts
    transport.close()


@respx.mock
def test_failover_second_base_on_connect_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    cfg = ApolloClientConfig(
        app_id="a",
        cluster="b",
        base_urls=("http://bad.example", "http://good.example"),
        max_attempts=1,
    )
    respx.get("http://bad.example/p").mock(side_effect=httpx.ConnectError("nope"))
    respx.get("http://good.example/p").mock(return_value=httpx.Response(200, json={}))
    transport = Transport(cfg)
    r = transport.get_path("/p")
    assert r.status_code == 200
    transport.close()


@respx.mock
def test_no_failover_on_404_with_two_bases(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    cfg = ApolloClientConfig(
        app_id="a",
        cluster="b",
        base_urls=("http://one.example", "http://two.example"),
        max_attempts=1,
    )
    r1 = respx.get("http://one.example/p").mock(return_value=httpx.Response(404))
    r2 = respx.get("http://two.example/p").mock(return_value=httpx.Response(200, json={}))
    transport = Transport(cfg)
    r = transport.get_path("/p")
    assert r.status_code == 404
    assert r1.called
    assert not r2.called
    transport.close()


@respx.mock
def test_all_bases_transport_error_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    cfg = ApolloClientConfig(
        app_id="a",
        cluster="b",
        base_urls=("http://bad1.example", "http://bad2.example"),
        max_attempts=1,
    )
    respx.get("http://bad1.example/p").mock(side_effect=httpx.ConnectError("a"))
    respx.get("http://bad2.example/p").mock(side_effect=httpx.ConnectError("b"))
    transport = Transport(cfg)
    with pytest.raises(ApolloTransportError):
        transport.get_path("/p")
    transport.close()


@respx.mock
def test_context_manager_closes(minimal_config: ApolloClientConfig) -> None:
    respx.get("http://config.example/p").mock(return_value=httpx.Response(200, json={}))
    with Transport(minimal_config) as transport:
        transport.get_path("/p")
        assert transport._client is not None
    assert transport._client is None


@respx.mock
def test_close_idempotent(minimal_config: ApolloClientConfig) -> None:
    respx.get("http://config.example/p").mock(return_value=httpx.Response(200, json={}))
    transport = Transport(minimal_config)
    transport.get_path("/p")
    transport.close()
    transport.close()
    assert transport._client is None


@respx.mock
def test_request_path_post_no_retry(minimal_config: ApolloClientConfig) -> None:
    route = respx.post("http://config.example/p").mock(return_value=httpx.Response(503))
    transport = Transport(minimal_config)
    r = transport.request_path("POST", "/p", operation="post_test")
    assert r.status_code == 503
    assert route.call_count == 1
    transport.close()
