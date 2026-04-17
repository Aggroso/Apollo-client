# Apollo-client — project plan (all phases)

This document is the **roadmap-level** view of the Apollo Config Service client library. It consolidates **Phase 0**, **Phase 1**, **Phase 2**, and **planned later work** from the product specification and execution plans. For day-to-day technical choices, see [DECISIONS.md](DECISIONS.md). For HTTP shapes and behavior, see [CONFIG_SERVICE_CONTRACT.md](CONFIG_SERVICE_CONTRACT.md).

---

## Goals (north star)

Deliver a reusable **Apollo** client (Python first) that:

- Mirrors a **layered SDK** pattern: `config`, `transport`, `raw/*`, `services/*`, typed errors, redaction, tests, docs (similar in spirit to layered HTTP clients such as [keycloak-client](https://github.com/Aggroso/keycloak-client)).
- Keeps **application merge policy** and **Pydantic `Settings` / `.env` lifecycle** in the consumer (e.g. Planar), unless an optional bridge is explicitly named and documented.
- Avoids confusion with **Apollo GraphQL** via distribution naming (`apollo-config-client`, import `apollo_client`).
- Provides **full CRUD** via both ConfigService (read) and OpenAPI (write) for complete Apollo management.
- Designed for **inexperienced developers** — simple API, `from_env()` helper, minimal code to connect.

**Explicit out of scope** for the core library (state in README): Pydantic app `Settings` lifecycle, Vite/`APOLLO_ENABLED` policy, Keycloak/Portal OIDC operations, and Docker Compose service discovery. See the root [README.md](../README.md).

---

## Phase 0 — Decisions, scaffolding, packaging

**Status:** completed.

**Intent**

- Lock **Python** floor, **httpx**-based HTTP, **sync-first** surface, **retry** philosophy (stdlib backoff; retryable statuses `429`, `502`, `503`, `504`), naming, license (**Apache-2.0**), tooling (**hatchling**, **pytest**, **respx**, **ruff**).
- Create an **installable** package with the full **module tree** (stubs acceptable): `config`, `transport`, `errors`, `redaction`, `models`, `raw/configs`, `services/merged_config`, `services/feature_flags`, `ApolloClient` facade.
- Add **docs/DECISIONS.md**, **docs/REFERENCES.md**, root README pointers, **TypeScript** deferred note under `typescript/README.md`, `.gitignore`.

**Non-goals:** No real `GET /configs/...`, no merge implementation, no CI requirement in the original Phase 0 scope (CI was added in Phase 1).

---

## Phase 1 — MVP (read path), documentation, testing

**Status:** completed (current release line **0.1.0**).

### Implementation

| Area | Delivered |
|------|-----------|
| Transport | Sync `httpx.Client`, timeouts, TLS verify, optional Bearer + headers, GET retries, **multi-base URL failover** (documented in DECISIONS + contract doc). |
| Raw API | `GET /configs/{appId}/{cluster}/{namespace}` → `ConfigServiceResponse`. |
| Models | Pydantic v2; missing/null `configurations` → `{}`; value coercion to string where needed. |
| Services | `fetch_merged` (ordered merge, **fail-fast**); `parse_feature_flags` (string → bool; unknown → `False`). |
| Errors / redaction | `ApolloClientError` hierarchy with `context` / redacted `details`. |
| Facade | `ApolloClient.get_config`, `fetch_merged`; module-level `get_config`, `fetch_merged`. |

### Documentation

- [CONFIG_SERVICE_CONTRACT.md](CONFIG_SERVICE_CONTRACT.md) — HTTP contract, retries, failover rules.
- [INTEGRATION_PLANAR.md](INTEGRATION_PLANAR.md) — how to adopt alongside Planar merge/skip-empty rules.
- [TESTING.md](TESTING.md) — pyramid, coverage, `e2e` marker, commands.
- [CHANGELOG.md](../CHANGELOG.md), updated [README.md](../README.md), [REFERENCES.md](REFERENCES.md).

### Testing and CI

- **Unit + integration** with **respx** (no network in default suite).
- **pytest-cov** with **100%** line and branch coverage on `apollo_client` (minimal `# pragma: no cover` only where justified).
- Optional **`@pytest.mark.e2e`** when `APOLLO_E2E_BASE_URL` is set; default pytest excludes `e2e`.
- **GitHub Actions**: Python 3.11–3.13, Ruff, pytest + coverage gate.

---

## Phase 2 — Full CRUD and ease-of-use (PRIORITY)

**Status:** **delivered** on release line **0.3.0** (CRUD + admin/runtime + CLI + expanded docs). Further hardening (gray release, consumer APIs) remains **Phase 3+** / gated per [PLAYBOOK_GAP_MATRIX.md](PLAYBOOK_GAP_MATRIX.md).

This phase transforms the library from **read-only** to **full CRUD** capabilities, enabling inexperienced developers to manage Apollo entirely from code.

### Implementation

| Area | Delivered | Developer Experience |
|------|-----------|---------------------|
| **from_env()** | Auto-read `APOLLO_APP_ID`, `APOLLO_CLUSTER`, `APOLLO_CONFIG_URL`, `APOLLO_TOKEN` from env | **Zero config** — just set env vars |
| **OpenAPI client** | Write path via `/openapi/v1/*` endpoints with token auth | Create/update/delete via code |
| **App/Project CRUD** | `create_app()`, `get_app()`, `list_apps()`, `delete_app()` | Create projects in Apollo |
| **Cluster CRUD** | `create_cluster()`, `get_cluster()`, `list_clusters()`, `delete_cluster()` | Manage clusters |
| **Namespace CRUD** | `create_namespace()`, `get_namespace()`, `list_namespaces()`, `delete_namespace()` | Create/manage namespaces |
| **Config Items CRUD** | `get_item()`, `create_item()`, `update_item()`, `delete_item()`, `create_or_update_item()` | Manage config keys |
| **Release** | `release_namespace()` — publish configs to clients | One call to release |
| **Token/API Keys** | `create_token()`, `list_tokens()`, `revoke_token()` | Generate access tokens |

### API Examples (for inexperienced developers)

```python
# Zero-config connect (just set env vars)
from apollo_client import from_env, ApolloOpenAPIClient

cfg = from_env()  # Auto-reads APOLLO_* env vars
with ApolloOpenAPIClient(cfg) as api:
    # Create a namespace with one call
    api.create_namespace(
        app_id="myapp",
        cluster="default",
        namespace="config",
        namespace_type="properties"
    )
    
    # Add a config item
    api.create_or_update_item(
        app_id="myapp",
        cluster="default",
        namespace="config",
        key="database_url",
        value="postgresql://localhost:5432/mydb"
    )
    
    # Release to clients
    api.release_namespace(
        app_id="myapp",
        cluster="default",
        namespace="config",
        release_title="Initial release",
        release_comment="First deployment"
    )
```

```python
# Using from_env() for read path - 3 lines to connect
from apollo_client import from_env, ApolloClient

config = from_env()  # Auto-config from APOLLO_* env vars
with ApolloClient(config) as client:
    configs = client.fetch_merged(["backend", "common", "application"])
    # Done!
```

### Environment variables supported (`from_env`)

| Variable | Required | Description |
|----------|----------|-------------|
| `APOLLO_CONFIG_URL` | Yes | Config Service base URL (e.g. `http://localhost:8080`) |
| `APOLLO_OPENAPI_URL` | No | Portal OpenAPI base URL (e.g. `http://localhost:8070`) |
| `APOLLO_APP_ID` | Yes | Apollo app/project ID |
| `APOLLO_CLUSTER` | No | Cluster name (default: `default`) |
| `APOLLO_TOKEN` | No | Bearer / Portal token (see [GETTING_STARTED.md](GETTING_STARTED.md)) |
| `APOLLO_PORTAL_ENV` | For env-prefixed Portal | e.g. `DEV` — required for admin reconcile, lock, paged items, rollback on env paths |

**Onboarding:** [GETTING_STARTED.md](GETTING_STARTED.md) lists every variable and copy-paste examples (no need to read package source).

### Module Structure (Phase 2)

```
apollo_client/
    __init__.py           # from_env(), ApolloClient, ApolloOpenAPIClient, ApolloRuntimeClient, …
    config.py             # ApolloClientConfig, ApolloOpenAPIConfig
    config_env.py         # from_env() — env var auto-discovery
    transport.py          # Transport (Config Service vs Portal)
    runtime.py            # ApolloRuntimeClient (read playbook surface)
    admin/                  # ApolloAdminClient, MutationResult, ReconcilePlan
    token_provider.py     # Static / refreshable tokens
    cli.py                  # apollo-admin entrypoint
    openapi/
        apps.py           # App CRUD
        clusters.py       # Cluster CRUD
        namespaces.py     # Namespace CRUD + lock
        items.py          # Config item CRUD + pagination helpers
        releases.py       # Release, latest, rollback
        tokens.py       # Token/API key management
    raw/
        configs.py        # ConfigService read
    services/
        merged_config.py
        feature_flags.py
    errors.py
    redaction.py
    models.py
```

---

## Phase 3 — Optional enhancements

Drawn from the original product spec ("may provide"). Prioritize based on consumer need.

| Theme | Ideas |
|-------|--------|
| **Caching** | In-memory cache per `(appId, cluster, namespace)` with optional TTL (Planar backend today caches until process exit). |
| **Async** | `httpx.AsyncClient` surface alongside sync (DECISIONS already allow a second mode in a future minor). |
| **Long polling / notifications** | Apollo-style config change notifications if you target full Apollo client parity; Planar read path does not require this today. |
| **OpenAPI / drift** | Optional validation against [apollo-openapi](https://github.com/apolloconfig/apollo-openapi) or captured schemas; drift tests in CI. |
| **Contract tests** | Port or mirror scenarios from consumer integration tests (e.g. production fail-hard, empty-string no-wipe) if snippets are available. |

---

## Phase 4 — TypeScript sibling (deferred)

**Status:** not started (`typescript/README.md` placeholder).

**Intent (when prioritized)**

- Configurable **base URL list**, retry + backoff, abort timeout, typed response + merge primitives.
- **No** Vite policy or `import.meta.env` logic inside the library.

---

## Planar adoption (downstream PR)

Suggested sequence (from the original spec):

1. Depend on published **`apollo-config-client`**.
2. Use `from_env()` for zero-config setup.
3. Replace or thin-wrap in-app `ApolloConfigClient` with library `ApolloClient` / `get_config`.
4. Keep **`config.py` merge** and **`_SKIP_EMPTY_APOLLO_OVERWRITE`** in Planar unless an approved in-library helper exists.
5. Frontend: optionally replace `apolloConfig.ts` internals with an npm package later; keep `loadFrontendConfigWithApolloPolicy` semantics in app code.

Details: [INTEGRATION_PLANAR.md](INTEGRATION_PLANAR.md).

---

## Document index

| Document | Role |
|----------|------|
| [DECISIONS.md](DECISIONS.md) | Locked defaults and behavior notes |
| [CONFIG_SERVICE_CONTRACT.md](CONFIG_SERVICE_CONTRACT.md) | Read API contract |
| [INTEGRATION_PLANAR.md](INTEGRATION_PLANAR.md) | Planar-specific adoption |
| [TESTING.md](TESTING.md) | How we test and gate coverage |
| [REFERENCES.md](REFERENCES.md) | Upstream and tooling links |
| [CHANGELOG.md](../CHANGELOG.md) | Released changes |
| [README.md](../README.md) | Install, quick start, out-of-scope list |

---

## Maintenance

When Apollo URLs, namespaces, or merge expectations change in the product, update **DECISIONS**, **CONFIG_SERVICE_CONTRACT**, and this file's phase descriptions so new contributors see one coherent story.

(End of file - total 240 lines)