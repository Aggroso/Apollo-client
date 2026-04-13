# API Reference

This reference describes the public Python API of `apollo_client` v0.2.0.

## Exports

```python
from apollo_client import (
    ApolloClient,
    ApolloClientConfig,
    ApolloOpenAPIClient,
    ApolloOpenAPIConfig,
    get_config,
    fetch_merged,
    parse_feature_flags,
    from_env,
    from_env_openapi_required,
    ApolloClientError,
    ApolloTransportError,
    ApolloApiError,
    ApolloValidationError,
)
```

## Configuration

### `ApolloClientConfig`

Primary config for read path and shared transport settings.

- `app_id: str`
- `cluster: str`
- `base_urls: Sequence[str]`
- `timeout_connect_s: float = 5.0`
- `timeout_read_s: float = 30.0`
- `timeout_total_s: float = 30.0`
- `verify_tls: bool = True`
- `max_attempts: int = 5`
- `retry_backoff_base_s: float = 0.5`
- `retry_backoff_max_s: float = 8.0`
- `headers: Mapping[str, str] = {}`
- `bearer_token: str | None = None`
- `openapi_base_url: str | None = None`
- `openapi_token: str | None = None`

### `ApolloOpenAPIConfig`

Specialized write-surface config type for OpenAPI workflows.

## Environment helpers

### `from_env(require_openapi: bool = False) -> ApolloClientConfig`
Builds config from `APOLLO_*` environment variables.

### `from_env_openapi_required() -> ApolloClientConfig`
Same as `from_env()` but requires `APOLLO_OPENAPI_URL`.

## Read path client

### `ApolloClient(config)`

Methods:
- `get_config(namespace: str) -> ConfigServiceResponse`
- `fetch_merged(namespaces: list[str]) -> dict[str, str]`
- context-manager support (`with ApolloClient(...) as c`)

## OpenAPI write client

### `ApolloOpenAPIClient(config)`

Apps:
- `create_app(app_id, name=None)`
- `get_app(app_id)`
- `list_apps()`
- `delete_app(app_id)`

Clusters:
- `create_cluster(app_id, cluster)`
- `get_cluster(app_id, cluster)`
- `list_clusters(app_id)`
- `delete_cluster(app_id, cluster)`

Namespaces:
- `create_namespace(app_id, cluster, namespace, namespace_type='properties')`
- `get_namespace(app_id, cluster, namespace)`
- `list_namespaces(app_id, cluster)`
- `delete_namespace(app_id, cluster, namespace)`

Items:
- `get_item(app_id, cluster, namespace, key)`
- `create_item(app_id, cluster, namespace, key, value)`
- `update_item(app_id, cluster, namespace, key, value)`
- `delete_item(app_id, cluster, namespace, key)`
- `create_or_update_item(app_id, cluster, namespace, key, value)`

Releases:
- `release_namespace(app_id, cluster, namespace, release_title, release_comment='')`

Tokens:
- `create_token(app_id, name)`
- `list_tokens(app_id)`
- `revoke_token(app_id, token_id)`

## Exceptions

- `ApolloClientError`
- `ApolloTransportError`
- `ApolloApiError`
- `ApolloValidationError`

Use `exc.context` and `exc.details` for machine-friendly diagnostics and safe debugging.
