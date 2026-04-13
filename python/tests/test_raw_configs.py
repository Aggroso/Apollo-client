"""Raw config GET + validation."""

from __future__ import annotations

import httpx
import pytest
import respx

from apollo_client.config import ApolloClientConfig
from apollo_client.errors import ApolloApiError, ApolloValidationError
from apollo_client.raw.configs import config_path, get_config
from apollo_client.transport import Transport


@pytest.fixture
def cfg() -> ApolloClientConfig:
    return ApolloClientConfig(
        app_id="myapp",
        cluster="default",
        base_urls=("http://apollo.test",),
        max_attempts=1,
    )


def test_config_path() -> None:
    assert config_path("a", "b", "c") == "/configs/a/b/c"


@respx.mock
def test_get_config_success(cfg: ApolloClientConfig) -> None:
    body = {
        "appId": "myapp",
        "cluster": "default",
        "namespaceName": "application",
        "configurations": {"KEY": "v"},
        "releaseKey": "rk",
    }
    respx.get("http://apollo.test/configs/myapp/default/application").mock(
        return_value=httpx.Response(200, json=body)
    )
    transport = Transport(cfg)
    r = get_config(transport, "myapp", "default", "application")
    assert r.configurations == {"KEY": "v"}
    transport.close()


@respx.mock
def test_get_config_bearer_header(cfg: ApolloClientConfig) -> None:
    cfg2 = ApolloClientConfig(
        app_id=cfg.app_id,
        cluster=cfg.cluster,
        base_urls=cfg.base_urls,
        max_attempts=1,
        bearer_token="secret-token",
    )
    route = respx.get("http://apollo.test/configs/myapp/default/ns").mock(
        return_value=httpx.Response(
            200,
            json={
                "appId": "myapp",
                "cluster": "default",
                "namespaceName": "ns",
                "configurations": {},
            },
        )
    )
    transport = Transport(cfg2)
    get_config(transport, "myapp", "default", "ns")
    assert route.calls[0].request.headers["Authorization"] == "Bearer secret-token"
    transport.close()


@respx.mock
def test_get_config_404(cfg: ApolloClientConfig) -> None:
    respx.get("http://apollo.test/configs/myapp/default/missing").mock(
        return_value=httpx.Response(404, text="not found")
    )
    transport = Transport(cfg)
    with pytest.raises(ApolloApiError) as ei:
        get_config(transport, "myapp", "default", "missing")
    assert ei.value.context["status_code"] == 404
    transport.close()


@respx.mock
def test_get_config_invalid_json(cfg: ApolloClientConfig) -> None:
    respx.get("http://apollo.test/configs/myapp/default/ns").mock(
        return_value=httpx.Response(200, text="not-json")
    )
    transport = Transport(cfg)
    with pytest.raises(ApolloValidationError, match="JSON"):
        get_config(transport, "myapp", "default", "ns")
    transport.close()


@respx.mock
def test_get_config_json_not_object(cfg: ApolloClientConfig) -> None:
    respx.get("http://apollo.test/configs/myapp/default/ns").mock(
        return_value=httpx.Response(200, json=[])
    )
    transport = Transport(cfg)
    with pytest.raises(ApolloValidationError, match="object"):
        get_config(transport, "myapp", "default", "ns")
    transport.close()


@respx.mock
def test_get_config_validation_error(cfg: ApolloClientConfig) -> None:
    respx.get("http://apollo.test/configs/myapp/default/ns").mock(
        return_value=httpx.Response(
            200,
            json={"appId": "myapp"},
        )
    )
    transport = Transport(cfg)
    with pytest.raises(ApolloValidationError, match="validation|failed"):
        get_config(transport, "myapp", "default", "ns")
    transport.close()
