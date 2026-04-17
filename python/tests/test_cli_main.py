"""apollo-admin CLI."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
import respx

from apollo_client.cli import main


@respx.mock
def test_cli_ensure_app(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    monkeypatch.setenv("APOLLO_CONFIG_URL", "http://cfg")
    monkeypatch.setenv("APOLLO_APP_ID", "app")
    monkeypatch.setenv("APOLLO_OPENAPI_URL", "http://api")
    monkeypatch.setenv("APOLLO_TOKEN", "tok")
    respx.get("http://api/openapi/v1/apps/x").mock(
        return_value=httpx.Response(200, json={"appId": "x"})
    )
    code = main(["ensure-app", "x"])
    assert code == 0


@respx.mock
def test_cli_sync_dry_run(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    monkeypatch.setenv("APOLLO_CONFIG_URL", "http://cfg")
    monkeypatch.setenv("APOLLO_APP_ID", "app")
    monkeypatch.setenv("APOLLO_OPENAPI_URL", "http://api")
    monkeypatch.setenv("APOLLO_TOKEN", "tok")
    monkeypatch.setenv("APOLLO_PORTAL_ENV", "DEV")
    p = tmp_path / "d.json"
    p.write_text(json.dumps({"a": "1"}), encoding="utf-8")
    items_url = "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns/items"
    respx.get(items_url).mock(
        return_value=httpx.Response(200, json={"content": [], "total": 0})
    )
    code = main(["sync-items", "app", "default", "ns", str(p), "--dry-run"])
    assert code == 0


def test_cli_sync_bad_json(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APOLLO_CONFIG_URL", "http://cfg")
    monkeypatch.setenv("APOLLO_APP_ID", "app")
    monkeypatch.setenv("APOLLO_OPENAPI_URL", "http://api")
    monkeypatch.setenv("APOLLO_TOKEN", "tok")
    p = tmp_path / "bad.json"
    p.write_text("[1,2]", encoding="utf-8")
    code = main(["sync-items", "app", "default", "ns", str(p)])
    assert code == 2


@respx.mock
def test_cli_publish_rollback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apollo_client.transport.time.sleep", lambda _s: None)
    monkeypatch.setenv("APOLLO_CONFIG_URL", "http://cfg")
    monkeypatch.setenv("APOLLO_APP_ID", "app")
    monkeypatch.setenv("APOLLO_OPENAPI_URL", "http://api")
    monkeypatch.setenv("APOLLO_TOKEN", "tok")
    monkeypatch.setenv("APOLLO_PORTAL_ENV", "DEV")
    rel = "http://api/openapi/v1/envs/DEV/apps/app/clusters/default/namespaces/ns/releases"
    respx.post(rel).mock(return_value=httpx.Response(200, json={}))
    rb = "http://api/openapi/v1/envs/DEV/releases/r1/rollback"
    respx.put(rb).mock(return_value=httpx.Response(200, text=""))
    assert main(["publish", "app", "default", "ns", "t", "--released-by", "u"]) == 0
    assert main(["rollback", "r1", "--operator", "u"]) == 0
