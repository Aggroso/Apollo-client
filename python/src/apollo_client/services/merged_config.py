"""Ordered multi-namespace merge."""

from __future__ import annotations

from typing import TYPE_CHECKING

from apollo_client.raw.configs import get_config

if TYPE_CHECKING:
    from apollo_client.transport import Transport


def fetch_merged(
    transport: Transport,
    app_id: str,
    cluster: str,
    namespaces: list[str],
) -> dict[str, str]:
    """Fetch each namespace and merge ``configurations`` left-to-right (later overwrites earlier).

    Fail-fast: the first HTTP or validation error propagates; no partial merge is returned.
    """
    merged: dict[str, str] = {}
    for ns in namespaces:
        response = get_config(transport, app_id, cluster, ns)
        merged.update(response.configurations)
    return merged
