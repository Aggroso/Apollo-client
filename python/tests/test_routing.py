"""OpenAPI routing helpers."""

from __future__ import annotations

import pytest

from apollo_client.openapi import routing


def test_items_collection_legacy() -> None:
    p = routing.items_collection_path(None, "a", "c", "ns")
    assert p == "/openapi/v1/apps/a/clusters/c/namespaces/ns/items"


def test_items_collection_env() -> None:
    p = routing.items_collection_path("DEV", "a", "c", "ns")
    assert "/envs/DEV/" in p


def test_item_key_path_encodes() -> None:
    p = routing.item_key_path("DEV", "a", "c", "ns", "a/b")
    assert "%2F" in p or "a%2Fb" in p


def test_releases_and_latest() -> None:
    assert "releases" in routing.releases_collection_path("E", "a", "c", "ns")
    assert routing.latest_active_release_path(None, "a", "c", "ns").endswith("/latest")


def test_rollback_path() -> None:
    assert "rollback" in routing.rollback_release_path("PRO", "rid-1")


def test_namespaces_paths() -> None:
    assert "namespaces" in routing.namespaces_collection_path("UAT", "a", "c")
    assert routing.namespace_detail_path(None, "a", "c", "ns").endswith("/ns")


def test_require_env_raises() -> None:
    with pytest.raises(ValueError, match="portal_env or explicit"):
        routing.namespace_lock_path("", "a", "c", "ns")
