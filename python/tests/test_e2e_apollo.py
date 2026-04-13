"""Optional live Apollo (not run in default CI)."""

from __future__ import annotations

import os

import httpx
import pytest

pytestmark = pytest.mark.e2e


@pytest.fixture
def e2e_base() -> str:
    url = os.environ.get("APOLLO_E2E_BASE_URL", "").rstrip("/")
    if not url:
        pytest.skip("APOLLO_E2E_BASE_URL not set")
    return url


def test_live_config_endpoint_responds(e2e_base: str) -> None:
    """Smoke request to a typical config path; status depends on deployment."""
    with httpx.Client(timeout=10.0) as client:
        r = client.get(f"{e2e_base}/configs/e2e-app/default/application")
    assert r.status_code in (200, 401, 403, 404)
