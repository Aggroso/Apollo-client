# API Reference — `apollo_client` **v0.3.0**

Public surface of the **`apollo-config-client`** distribution. For installation and env vars, start with [**GETTING_STARTED.md**](GETTING_STARTED.md).

---

## Package exports (`from apollo_client import …`)

```python
from apollo_client import (
    # Version
    __version__,
    # Config
    ApolloClientConfig,
    ApolloOpenAPIConfig,
    from_env,
    from_env_openapi_required,
    # Clients
    ApolloClient,
    ApolloRuntimeClient,
    ApolloOpenAPIClient,
    ApolloAdminClient,
    Transport,
    # Results / tokens
    MutationResult,
    StaticTokenProvider,
    ConfigServiceResponse,
    # Module-level helpers (Config Service)
    get_config,
    fetch_merged,
    parse_feature_flags,
    redact_sensitive,
    # Errors
    ApolloClientError,
    ApolloTransportError,
    ApolloApiError,
    ApolloValidationError,
)
```

**Additional types (admin plans, not re-exported at package root):**

```python
from apollo_client.admin.models import KeyMutation, ReconcilePlan
from apollo_client.token_provider import (
    ApolloTokenProvider,
    RefreshingPortalTokenProvider,
)
```

---

## `ApolloClientConfig` (dataclass, frozen)

Immutable settings shared by **Config Service** reads and optional **Portal** fields.

| Field | Type | Default | Purpose |
|-------|------|---------|---------|
| `app_id` | `str` | (required) | Application id. |
| `cluster` | `str` | (required) | Cluster name. |
| `base_urls` | `Sequence[str]` | `()` | Config Service base URLs (failover order). |
| `timeout_connect_s` | `float` | `5.0` | Connect timeout (seconds). |
| `timeout_read_s` | `float` | `30.0` | Read timeout. |
| `timeout_total_s` | `float` | `30.0` | Total timeout. |
| `verify_tls` | `bool` | `True` | TLS certificate verification. |
| `max_attempts` | `int` | `5` | Max attempts per base URL (GET retries). |
| `retry_backoff_base_s` | `float` | `0.5` | Backoff base (Config Service transport). |
| `retry_backoff_max_s` | `float` | `8.0` | Backoff cap. |
| `headers` | `Mapping[str, str]` | `{}` | Extra headers on every request. |
| `bearer_token` | `str \| None` | `None` | Bearer value for Config Service (no `Bearer ` prefix stored). |
| `openapi_base_url` | `str \| None` | `None` | Portal root URL. |
| `openapi_token` | `str \| None` | `None` | Portal token (falls back to `bearer_token` if unset). |
| `portal_env` | `str \| None` | `None` | Env label for `/openapi/v1/envs/{env}/...` routes. |
| `openapi_timeout_*` | `float \| None` | `None` | Override Portal connect/read/total timeouts. |
| `openapi_max_attempts` | `int \| None` | `None` | Override Portal retry count. |
| `openapi_retry_backoff_*` | `float \| None` | `None` | Override Portal backoff. |
| `openapi_authorization_bearer` | `bool` | `True` | If `False`, send raw `Authorization: <token>`. |
| `openapi_use_legacy_paths` | `bool` | `False` | If `True`, OpenAPI paths omit `/envs/{env}/`. |
| `correlation_header_name` | `str \| None` | `None` | If set, add this header per request. |
| `correlation_id_supplier` | `Callable[[], str] \| None` | `None` | Callable returning correlation value. |
| `metrics_hook` | `Callable[[str, float, bool, int \| None], None] \| None` | `None` | `(operation, elapsed_s, success, status_or_none)`. |
| `token_provider` | `object \| None` | `None` | `ApolloTokenProvider` for split/refresh tokens. |

Validation: `max_attempts >= 1`; if `openapi_max_attempts` is set, it must be `>= 1`.

---

## `ApolloOpenAPIConfig` (dataclass, frozen)

Secondary config type focused on OpenAPI-only scenarios (optional; many apps use **`ApolloClientConfig`** only).

---

## Environment helpers

### `from_env(*, require_openapi: bool = False) -> ApolloClientConfig`

Reads **`APOLLO_CONFIG_URL`**, **`APOLLO_APP_ID`**, optional **`APOLLO_CLUSTER`**, **`APOLLO_TOKEN`**, **`APOLLO_OPENAPI_URL`**, **`APOLLO_PORTAL_ENV`**. Raises **`ValueError`** if required vars are missing.

### `from_env_openapi_required() -> ApolloClientConfig`

Same as **`from_env(require_openapi=True)`** — requires **`APOLLO_OPENAPI_URL`**.

---

## `ApolloClient` (Config Service facade)

- **`__init__(config: ApolloClientConfig)`**
- **`get_config(namespace: str) -> ConfigServiceResponse`**
- **`fetch_merged(namespaces: list[str]) -> dict[str, str]`** — ordered merge; later namespaces override keys.
- Context manager: **`with ApolloClient(cfg) as c:`** — closes transport on exit.
- **`transport`**: underlying **`Transport`** (advanced use).

---

## `ApolloRuntimeClient` (playbook read names)

Same transport stack as **`ApolloClient`** for reads; method names match integration docs / playbook.

- **`get_namespace_config(namespace: str) -> ConfigServiceResponse`**
- **`get_merged_config(namespaces_in_order: list[str]) -> dict[str, str]`**
- **`get_feature_flags(namespace: str = "feature-flags") -> dict[str, bool]`** — may raise **`ApolloApiError`** (e.g. 404 if namespace missing); catch in app if optional.
- Context manager support.

---

## `ConfigServiceResponse` (Pydantic model)

| Field | Type |
|-------|------|
| `appId` | `str` |
| `cluster` | `str` |
| `namespaceName` | `str` |
| `configurations` | `dict[str, str]` |
| `releaseKey` | `str \| None` |

---

## `ApolloOpenAPIClient` (Portal facade)

Requires **`config.openapi_base_url`**. Uses a **Portal** `Transport` (separate timeouts/retries from Config Service when overrides set).

**Env resolution:** each method accepts optional **`env=`**. If omitted, **`config.portal_env`** is used when **`openapi_use_legacy_paths`** is `False`. Legacy mode passes `env` through unchanged.

### Apps

- `create_app(app_id, name=None) -> dict`
- `get_app(app_id) -> dict`
- `list_apps() -> list[dict]`
- `delete_app(app_id) -> dict`

### Clusters

- `create_cluster(app_id, cluster) -> dict`
- `get_cluster(app_id, cluster) -> dict`
- `list_clusters(app_id) -> list[dict]`
- `delete_cluster(app_id, cluster) -> dict`

### Namespaces

- `create_namespace(app_id, cluster, namespace, namespace_type="properties", *, env=None) -> dict`
- `get_namespace(app_id, cluster, namespace, *, env=None) -> dict`
- `list_namespaces(app_id, cluster, *, env=None) -> list[dict]`
- `delete_namespace(app_id, cluster, namespace, *, env=None) -> dict`
- `get_namespace_lock(app_id, cluster, namespace, *, env=None) -> dict` — requires resolved **`env`** (`portal_env` or `env=`).

### Items

- `get_item(app_id, cluster, namespace, key, *, env=None) -> dict`
- `create_item(..., *, env=None, created_by=None, comment=None) -> dict`
- `update_item(..., *, env=None, modified_by=None, comment=None, create_if_not_exists=None) -> dict`
- `delete_item(..., *, env=None, operator=None) -> dict`
- `create_or_update_item(..., *, env=None, created_by=None, modified_by=None) -> dict`

### Releases

- `release_namespace(app_id, cluster, namespace, release_title, release_comment="", *, env=None, released_by=None) -> dict`
- `get_latest_active_release(app_id, cluster, namespace, *, env=None) -> dict`
- `rollback_release(release_id, operator, *, env=None) -> dict` — requires resolved **`env`**.

### Pagination

- `list_items_paged(app_id, cluster, namespace, *, env=None, page=0, size=50) -> dict` — requires resolved **`env`**.

### Tokens

- `create_token(app_id, name) -> dict`
- `list_tokens(app_id) -> list[dict]`
- `revoke_token(app_id, token_id) -> dict`

Context manager closes Portal transport.

---

## `ApolloAdminClient` (ensure + reconcile)

Requires **`openapi_base_url`** and uses Portal transport. **`dry_run_reconcile`**, **`apply_plan`**, **`ensure_namespace_items`** require **`portal_env`** (or per-call **`env=`**).

### Methods

- **`ensure_app(app_id, name=None) -> MutationResult`**
- **`ensure_namespace(app_id, cluster, namespace, namespace_type="properties", *, env=None) -> MutationResult`**
- **`dry_run_reconcile(app_id, cluster, namespace, desired, *, env=None) -> ReconcilePlan`**
- **`apply_plan(plan, app_id, cluster, namespace, desired, *, env=None, publish=True, fail_fast=True, ...) -> MutationResult`**
- **`ensure_namespace_items(app_id, cluster, namespace, key_values, *, env=None, publish=True, fail_fast=True, ...) -> MutationResult`**
- **`get_namespace_lock(...)`, `list_items_paged(...)`, `get_latest_active_release(...)`, `rollback_release(...)`** — delegates to OpenAPI layer with env resolution.

### `MutationResult`

| Field | Meaning |
|-------|---------|
| `created`, `updated`, `unchanged` | Aggregate flags. |
| `published_release_id` | Set when a release was published and id returned. |
| `warnings`, `errors` | Human-readable lists (no secrets). |
| `per_key` | List of **`KeyMutation`**. |
| `raw` | Extra dict (e.g. raw release payload). |

### `ReconcilePlan` / `KeyMutation`

Used with **`dry_run_reconcile`** / **`apply_plan`**. `KeyMutation` has **`key`**, **`status`** (`created` \| `updated` \| `unchanged` \| `skipped` \| `failed`), **`detail`**.

---

## Module-level helpers

- **`get_config(transport, app_id, cluster, namespace) -> ConfigServiceResponse`**
- **`fetch_merged(transport, app_id, cluster, namespaces) -> dict[str, str]`**
- **`parse_feature_flags(configurations: Mapping[str, str]) -> dict[str, bool]`**

---

## Token providers

- **`StaticTokenProvider(config_service=..., portal=...)`** — fixed strings; implements **`ApolloTokenProvider`**.
- **`RefreshingPortalTokenProvider`** — portal refresh with backoff/circuit; see source module `token_provider.py` only if you need constructor kwargs (`max_refresh_attempts`, etc.).

---

## `Transport` (advanced)

Low-level synchronous HTTP with retries and failover. Most apps use **`ApolloClient`** / **`ApolloOpenAPIClient`** instead.

---

## Exceptions

All inherit **`ApolloClientError`**.

- **`ApolloTransportError`** — connectivity, TLS, timeouts.
- **`ApolloApiError`** — non-success HTTP; **`context`** includes `operation`, `status_code`, etc.; **`details`** is redacted text/JSON snippet.
- **`ApolloValidationError`** — parsing / contract violations.

---

*Aligned with **`apollo_client.__version__` == `0.3.0`**. For changes between releases, see [UPGRADING.md](UPGRADING.md) and [CHANGELOG.md](../CHANGELOG.md).*
