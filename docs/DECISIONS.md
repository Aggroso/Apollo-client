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

- **Current release line**: `0.3.0` — read path + OpenAPI CRUD + env helper + **`ApolloRuntimeClient`**, **`ApolloAdminClient`**, token providers, **`apollo-admin`**, env-prefixed Portal routes.
- **Policy**: `main` remains installable; tags follow SemVer.

**Integrators:** procedural onboarding is in [**GETTING_STARTED.md**](GETTING_STARTED.md) (no source dive required).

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

- **Config Service**: Optional static `Authorization: Bearer <token>` via `bearer_token` or `ApolloTokenProvider.config_service_token()`.
- **Portal**: `openapi_token` or provider `portal_token()`; optional **`openapi_authorization_bearer=False`** for raw `Authorization: <token>` (see §14).
- **Token provider**: `ApolloTokenProvider` protocol in `apollo_client.token_provider` — static and refresh-friendly implementations.

## 7a. OpenAPI write surface

- `ApolloOpenAPIClient` is part of the primary package for write operations under `/openapi/v1/*`.
- Auth, env-prefixed paths, operator fields, and rollback semantics: see **[OPENAPI_CONTRACT.md](./OPENAPI_CONTRACT.md)** and **§14** (dual transport).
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

## 14. Config Service vs Portal (dual transport contract)

- **Two logical surfaces**: Config Service reads (`GET /configs/...`) vs Portal OpenAPI writes (`/openapi/v1/...`). Do not assume one base URL or one retry policy for both.
- **Configuration**: `ApolloClientConfig.base_urls` targets Config Service; `openapi_base_url` targets Portal. Optional `openapi_timeout_*`, `openapi_max_attempts`, and `openapi_retry_*` override Portal-only behavior when set; otherwise Config Service defaults apply to both for backward compatibility.
- **Implementation**: `Transport(config, role="config"|"portal")` — Portal transport resolves auth from `openapi_token` then `bearer_token`, and honors `openapi_authorization_bearer` (when `False`, send raw `Authorization: <token>` for consumer deployments that reject a `Bearer` prefix).
- **Correlation**: optional `correlation_header_name` + `correlation_id_supplier` add a per-request id on both roles when configured.
- **Metrics**: optional `metrics_hook(operation, elapsed_s, success, status_code)` — no-op default; must not receive secrets.

## 15. AdminService vs Portal OpenAPI

- **Supported workflows** for this library are **Portal OpenAPI + Config Service** only.
- **AdminService** and direct Portal DB scripting are **deprecated for supported workflows** in this package. An optional adapter behind the same admin facade would be **experimental** and must not be required for core tests.

## 16. OpenAPI path variants (`env` prefix)

- Upstream OpenAPI platform docs use **`/openapi/v1/envs/{env}/apps/{appId}/clusters/...`** for lock, items (with pagination), releases (including `releases/latest`), and rollback.
- Legacy **`/openapi/v1/apps/{appId}/clusters/...`** (no env) remains for backward compatibility when **`portal_env` is unset** and callers omit per-method `env`.
- When **`portal_env`** is set (or per-call `env=...`), the client uses env-prefixed paths and sends **operator identity fields** required by upstream (`releasedBy`, `dataChangeCreatedBy`, `dataChangeLastModifiedBy`, delete `operator` query param) — see [OPENAPI_CONTRACT.md](./OPENAPI_CONTRACT.md).

## 17. Release approval gates (Phase H)

- **Default for core library**: **out of scope** — `publish` / `release_namespace` assumes no blocking approval workflow unless explicitly integrated later. Callers with approval gates must complete approval out-of-band or extend the library after verifying endpoints on their pinned Apollo version.

## 18. Concurrency on the same namespace

- The library **does not** serialize concurrent writers across processes. Callers must **serialize** automation per `(app_id, cluster, namespace)` (CI mutex, queue) or handle Apollo conflicts using **stable** `operation` + HTTP status in `ApolloApiError.context` (`409`-style responses when applicable).

## 19. SemVer and deprecation (split defaults)

- Introducing **dual transport defaults** or flipping default OpenAPI paths to env-only is a **minor** bump when legacy shims remain for at least one release with deprecation warnings, unless the team explicitly chooses a **major** bump. Document breaking removals in [UPGRADING.md](./UPGRADING.md).

## 20. Token provider refresh failures

- `ApolloTokenProvider` refresh (when implemented with rotation): **bounded retries + backoff**, **fail-closed** for admin writes after exhaustion, optional **circuit-break** cooldown; **never log raw tokens** on failure (use redaction utilities).
