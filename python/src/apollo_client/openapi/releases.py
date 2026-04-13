from __future__ import annotations

from apollo_client.openapi._common import ensure_dict, request_json
from apollo_client.transport import Transport


def release_namespace(
    transport: Transport,
    base_urls: tuple[str, ...],
    app_id: str,
    cluster: str,
    namespace: str,
    release_title: str,
    release_comment: str = "",
) -> dict:
    path = f"/openapi/v1/apps/{app_id}/clusters/{cluster}/namespaces/{namespace}/releases"
    body = {"releaseTitle": release_title, "releaseComment": release_comment}
    return ensure_dict(
        request_json(transport, base_urls, "POST", path, operation="release_namespace", body=body)
    )
