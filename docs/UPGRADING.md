# Upgrade Guide

## Upgrade to 0.3.0

Version **0.3.0** adds **runtime** and **admin** clients, env-prefixed Portal routes, token providers, and the **`apollo-admin`** CLI. Read-path APIs from **0.2.x** remain compatible.

### New capabilities (optional to adopt)

- **`ApolloRuntimeClient`** — same reads as **`ApolloClient`** with playbook method names.
- **`ApolloAdminClient`** — `ensure_*`, `dry_run_reconcile`, `apply_plan`, `ensure_namespace_items` (requires **`portal_env`** / `APOLLO_PORTAL_ENV` for env-scoped Portal).
- **`StaticTokenProvider` / `RefreshingPortalTokenProvider`** — split Config vs Portal tokens or refresh Portal tokens.
- **`apollo-admin`** — console script from `[project.scripts]`.

### Documentation

- Start with [**GETTING_STARTED.md**](GETTING_STARTED.md) for env vars (**`APOLLO_PORTAL_ENV`** replaces any informal **`APOLLO_ENV`** documentation you may have copied earlier).

### Migration checklist

- [ ] If you use Portal **env** APIs (lock, paged items, admin reconcile), set **`APOLLO_PORTAL_ENV`** (or `portal_env=` on config).
- [ ] CI jobs: consider replacing ad-hoc OpenAPI scripts with **`ApolloAdminClient`** + **`dry_run_reconcile`**.
- [ ] No code change required for existing **`ApolloClient`** / **`ApolloOpenAPIClient`**-only integrations.

## Upgrade to 0.2.0

Version `0.2.0` adds OpenAPI CRUD and env-based setup while keeping existing read APIs compatible.

### New APIs

- `from_env()`
- `from_env_openapi_required()`
- `ApolloOpenAPIClient`
- OpenAPI CRUD method set

### Behavior notes

- `ApolloClient` read-path API remains compatible with `0.1.x`.
- `Transport` now supports generic method requests internally.
- Non-idempotent write operations are not automatically retried.

### Migration examples

#### Old (0.1.x)

```python
from apollo_client import ApolloClient, ApolloClientConfig

cfg = ApolloClientConfig(app_id="myapp", cluster="default", base_urls=("http://cfg",))
with ApolloClient(cfg) as c:
    data = c.fetch_merged(["application"])
```

#### New optional (0.2.0)

```python
from apollo_client import from_env, ApolloOpenAPIClient

cfg = from_env(require_openapi=True)
with ApolloOpenAPIClient(cfg) as api:
    api.create_or_update_item("myapp", "default", "application", "K", "V")
```

### Upgrade checklist

- [ ] Confirm environment variables are set for your use case.
- [ ] Keep existing read tests and add write-surface tests if adopting OpenAPI.
- [ ] Review token handling and redaction requirements in logs.
