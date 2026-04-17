# OpenAPI write contract

Describes the Portal OpenAPI surface implemented by `ApolloOpenAPIClient` and low-level `apollo_client.openapi.*` helpers.

**Using this client:** follow [**GETTING_STARTED.md**](GETTING_STARTED.md) for env vars (`APOLLO_OPENAPI_URL`, `APOLLO_PORTAL_ENV`, tokens), then [**API_REFERENCE.md**](API_REFERENCE.md) for each method.

## Base path

- Prefix: `/openapi/v1/*`
- Base URL: `openapi_base_url` or `APOLLO_OPENAPI_URL`
- **Env-prefixed routes** (recommended, matches [upstream Open API platform](https://github.com/apolloconfig/apollo/blob/master/docs/en/portal/apollo-open-api-platform.md)): enabled when **`portal_env`** is set on `ApolloClientConfig`, or when a method receives explicit `env=...`.

## Authentication

| Mode | Header |
|------|--------|
| Default | `Authorization: Bearer <token>` using `openapi_token` if set, else `bearer_token`. |
| Raw consumer token | Set `openapi_authorization_bearer=False` on config — sends `Authorization: <token>` without a `Bearer` prefix (some deployments expect the raw consumer token). |

Tokens are **never** echoed in exception messages; error bodies are redacted.

## Path layout

### With `env` (`portal_env` or per-call `env`)

- Lock: `GET /openapi/v1/envs/{env}/apps/{appId}/clusters/{cluster}/namespaces/{namespace}/lock`
- Items collection: `/openapi/v1/envs/{env}/apps/{appId}/clusters/{cluster}/namespaces/{namespace}/items`
- Item by key: `.../items/{key}` (key should be URL-encoded when needed)
- Releases: `POST .../releases` (publish), `GET .../releases/latest` (active release)
- Rollback: `PUT /openapi/v1/envs/{env}/releases/{releaseId}/rollback?operator={operator}`
- Pagination: `GET .../items?page=&size=` (Portal **≥ 2.1.0** per upstream)

### Legacy (no `env`)

- Paths without `/envs/{env}/` segment, as used before `portal_env` — kept for backward compatibility. Some fields required by env APIs (e.g. `dataChangeCreatedBy`) are omitted on legacy calls.

## Editor vs publisher (lock policy)

When `namespace.lock.switch` is enabled in Apollo, **the publisher (`releasedBy`) must not be the same person as the last editor**. Use `get_namespace_lock` and namespace metadata to choose identities. Publish failures return `ApolloApiError` with `context["operation"]="release_namespace"` and HTTP **403** in typical forbidden cases — see [ERROR_CODE_CATALOG.md](./ERROR_CODE_CATALOG.md).

## Supported resource methods (high level)

- Apps, clusters, namespaces, items, releases, tokens (CRUD as documented in prior releases).
- **Added**: `get_namespace_lock`, `list_items_paged`, `get_latest_active_release`, `rollback_release` (env-aware).
- **Encoded keys**: if your Portal exposes alternate routes for non-URL-safe keys, add them after verifying your version; helpers may use URL-encoding of `key` in the path for env routes.

## Error and retry behavior

- HTTP `>=400`: `ApolloApiError` with redacted `details` and `context` (`operation`, `status_code`, `retryable` where applicable).
- Non-idempotent methods are not auto-retried unless explicitly overridden.

## Non-goals

- OpenAPI schema drift checks against live Portal at import time.
- Release **approval workflows** (blocking gates) — see [DECISIONS.md §17](./DECISIONS.md).
