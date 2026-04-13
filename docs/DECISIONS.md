# Binding decisions

This file is the source of truth for packaging, transport behavior, and tests. Update it when decisions change; keep `pyproject.toml` and README in sync.

## 1. Runtime

- **`requires-python`**: `>=3.11`
- **Rationale**: Modern typing and asyncio patterns; align the upper bound with your consumer (e.g. Planar backend) before the first stable tag. No `<3.14` cap is set until CI proves compatibility.

## 2. Distribution and import names

| Role | Value |
|------|--------|
| PyPI / distribution name | `apollo-config-client` |
| Import package | `apollo_client` |
| Repository layout | [`python/src/apollo_client/`](../python/src/apollo_client/) |

**Naming note:** “Apollo” overlaps with Apollo GraphQL on PyPI; the distribution name `apollo-config-client` signals Apollo **Config Service**, not GraphQL.

## 3. Versioning until first tag

- **Current release line**: `0.2.0` — read path + OpenAPI CRUD + env helper.
- **Policy**: `main` remains installable; tags follow SemVer.

## 3a. Base URLs

- **`base_urls`:** must be non-empty for successful requests. The dataclass does not forbid an empty tuple; the transport raises `ApolloTransportError("no base_urls configured")` if it is empty when calling `get_path`.

## 3b. Multi-base URL failover (Phase 1)

- **`base_urls` order matters:** try the first URL first, then the next on transport failure or after retryable status retries are exhausted for that base.
- **No failover** on immediate non-retryable HTTP responses such as `404` or `401` (same path is assumed across mirrors). See [`CONFIG_SERVICE_CONTRACT.md`](CONFIG_SERVICE_CONTRACT.md).

## 4. HTTP stack

- **Library**: `httpx` only for HTTP (no `requests` in this package).
- **v0.1 primary surface**: **synchronous** `httpx.Client` first (Planar backend today uses sync `requests`; migration path is sync httpx).
- **Async**: Optional second surface (`httpx.AsyncClient`) may be added in the same major line; Phase 0 leaves a transport skeleton that can hold either.

## 5. Timeouts

- **Model**: **Connect + read + total** (or total as ceiling) — Phase 1 implements using `httpx.Timeout`.
- **Neutral defaults** (not Planar-specific until you opt in): connect `5.0`s, read `30.0`s, total `30.0`s — documented again in Phase 1 code.

## 6. Retries (Phase 1 behavior; locked policy here)

- **Scope**: **GET only**, idempotent config fetches.
- **Implementation**: **Stdlib-only** exponential backoff loop (no `tenacity` dependency unless we revisit).
- **Default max attempts**: `5` (including the first try).
- **Backoff**: exponential base `0.5`s, cap `8.0`s between attempts (adjustable in config).
- **Retryable HTTP status codes**: `429`, `502`, `503`, `504`.
- **Never retry**: `401`, `403`, other `4xx` (except `429`), JSON decode failures, Pydantic validation errors, malformed usage.

## 7. Authentication

- **v0.1**: Optional static `Authorization: Bearer <token>` via config headers or dedicated field.
- **Later**: Optional callable / token provider — TBD in a future DECISIONS revision.

## 7a. OpenAPI write surface

- `ApolloOpenAPIClient` is part of the primary package for write operations under `/openapi/v1/*`.
- OpenAPI auth token is configured via `openapi_token`/`APOLLO_TOKEN`; values are redacted in errors.
- `from_env()` populates both read and openapi config fields.

## 8. Merge and app policy

- **Library responsibility**: Ordered merge of `configurations` maps (later namespace overwrites earlier).
- **Skip-empty-overwrite**, Pydantic `Settings`, `.env` lifecycle: **application** concerns unless we add an explicit optional helper — see README “Out of scope” (spec section 6 verbatim in a later doc pass).

## 9. Models

- **Pydantic**: v2 only.
- **Lower bound**: `pydantic>=2.0` in `pyproject.toml` (tighten to `>=2.4` or similar after CI matrix is set).

## 10. Errors and redaction

- **Hierarchy**: `ApolloClientError` → `ApolloTransportError`, `ApolloApiError`, `ApolloValidationError`.
- **Shape**: `context` (operation, status_code, retryable, etc.) and redacted `details` for safe display/logging.
- **Redaction**: Implemented in [`redaction.py`](../python/src/apollo_client/redaction.py) using key-name fragments (`client_secret`, `api_key`, `password`, `jwt`, `token`, `secret`, `authorization`, `credential`) plus Bearer token patterns in plain text.

## 11. Tooling

| Tool | Role |
|------|------|
| `hatchling` | Build backend (PEP 517) |
| `pytest` | Tests |
| `pytest-cov` | Coverage gate (`apollo_client` package, branch coverage) |
| `respx` | Mock `httpx` in Phase 1 |
| `ruff` | Lint + format |

- **mypy**: Optional later.
- **CI**: GitHub Actions — Python 3.11–3.13, Ruff, pytest with `--cov-fail-under=100`, default suite excludes `e2e` marker.

## 12. TypeScript sibling

- **Deferred**: Python-first; no `typescript/src` scaffold. See [`typescript/README.md`](../typescript/README.md).

## 13. License

- **SPDX**: `Apache-2.0` (aligned with [apolloconfig/apollo](https://github.com/apolloconfig/apollo) upstream).
