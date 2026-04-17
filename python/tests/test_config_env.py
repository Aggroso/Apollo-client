"""Environment config helpers."""

from __future__ import annotations

import pytest

from apollo_client.config_env import from_env, from_env_openapi_required


def test_from_env_success(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APOLLO_CONFIG_URL", "http://cfg")
    monkeypatch.setenv("APOLLO_APP_ID", "myapp")
    monkeypatch.setenv("APOLLO_CLUSTER", "default")
    monkeypatch.setenv("APOLLO_OPENAPI_URL", "http://api")
    monkeypatch.setenv("APOLLO_TOKEN", "tok")
    monkeypatch.setenv("APOLLO_PORTAL_ENV", "DEV")
    cfg = from_env()
    assert cfg.base_urls == ("http://cfg",)
    assert cfg.openapi_base_url == "http://api"
    assert cfg.openapi_token == "tok"
    assert cfg.portal_env == "DEV"


def test_from_env_missing_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("APOLLO_CONFIG_URL", raising=False)
    monkeypatch.delenv("APOLLO_APP_ID", raising=False)
    with pytest.raises(ValueError):
        from_env()


def test_from_env_openapi_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APOLLO_CONFIG_URL", "http://cfg")
    monkeypatch.setenv("APOLLO_APP_ID", "myapp")
    monkeypatch.delenv("APOLLO_OPENAPI_URL", raising=False)
    with pytest.raises(ValueError):
        from_env_openapi_required()
