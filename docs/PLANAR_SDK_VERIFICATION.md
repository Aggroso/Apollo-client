# Verifying this SDK against Planar (and whether to replace in-repo Apollo code)

**Before this doc:** complete procedural onboarding in [**GETTING_STARTED.md**](GETTING_STARTED.md) (install, env vars, first Python calls, CLI) — written for developers who are **not** reading the package source.

This document is for **Planar** (or any consumer) to validate the `apollo-config-client` package against a real Apollo deployment and to decide **how much** application-side Apollo logic should move into the SDK.

## 1. Live end-to-end script (recommended first step)

The repo includes a **single runnable scenario** that walks the stack in order:

| Step | What it exercises |
|------|---------------------|
| 1–4 | **Config Service:** `ApolloRuntimeClient` (single namespace, merged namespaces, feature flags if present), then `ApolloClient` facade |
| 5–7 | **Portal OpenAPI (read):** `get_app`, `get_namespace`, optional `get_namespace_lock` + `list_items_paged` when `APOLLO_PORTAL_ENV` is set |
| 8 | **Admin (read-only):** `ApolloAdminClient.dry_run_reconcile` |
| 9–12 | **Optional `--write-smoke`:** idempotent `ensure_app`, `ensure_namespace`, `ensure_namespace_items` with **no publish** |

### Prerequisites

From [`python/`](../python/) with a venv and `pip install -e ".[dev]"`:

```bash
export APOLLO_CONFIG_URL="https://your-config-service:8080"
export APOLLO_APP_ID="your-app-id"
export APOLLO_CLUSTER="default"   # optional
export APOLLO_TOKEN="..."         # if your deployment requires it

# For Portal sections (5–8) and write-smoke:
export APOLLO_OPENAPI_URL="https://your-portal:8070"
export APOLLO_PORTAL_ENV="DEV"    # or UAT / PROD per your Apollo layout

# Optional tuning:
# export APOLLO_VERIFY_NAMESPACE=application
# export APOLLO_VERIFY_MERGE_NAMESPACES=application,common
# export APOLLO_WRITE_SMOKE_KEY=__apollo_sdk_verify__
```

### Commands

**Read-only (safe on production Config Service; Portal calls are GETs + dry-run only):**

```bash
cd python
PYTHONPATH=src python scripts/live_full_stack_scenario.py
```

**Include small idempotent writes (Portal only; still `publish=False`):**

```bash
PYTHONPATH=src python scripts/live_full_stack_scenario.py --write-smoke
```

Use `--write-smoke` only against a **non-production** Portal or a dedicated test app/namespace. It touches a single key (default `__apollo_sdk_verify__`).

Automated optional pytest E2E remains a minimal smoke (`tests/test_e2e_apollo.py`); it does **not** replace this script for full coverage.

## 2. When it is a good idea to replace “most” Planar Apollo code

**Good fit — move into the SDK + thin app glue:**

- **Config reads:** merged namespaces, feature flags, transport (timeouts, failover, retries on GET), redaction, typed errors.
- **Portal automation:** app/namespace/item lifecycle, **`ensure_*`**, **`dry_run_reconcile`**, **`apply_plan`**, conditional publish, rollback/latest/list patterns that match your pinned Apollo OpenAPI.
- **Operational CLI:** `apollo-admin` for CI (see [`README.md`](../README.md) and [`docs/TESTING.md`](TESTING.md)).

**Keep in Planar (application domain):**

- **Merge policy and `Settings` lifecycle** — which namespaces to load, precedence, secrets binding, environment-specific composition (the SDK intentionally does not own this).
- **Keycloak / Portal OIDC** and any **human approval** flows — still [out of scope](PROJECT_PLAN.md) for the core library unless you add a separate integration package.
- **Business rules** — what “desired config” means for your product (only the SDK’s shape of inputs/outputs is shared).

**Decision rule:** if Planar code is mostly “HTTP to Apollo + retries + parsing,” **centralize it here**. If it encodes **product semantics** or **identity brokering**, **keep it in Planar** and call this SDK from a small adapter layer.

## 3. Risk checklist before a large cutover

1. **Path variant:** env-prefixed OpenAPI (`/openapi/v1/envs/{env}/...`) vs legacy app paths — align with [`docs/OPENAPI_CONTRACT.md`](OPENAPI_CONTRACT.md) and `openapi_use_legacy_paths` / `APOLLO_PORTAL_ENV`.
2. **Auth header shape:** Bearer vs raw consumer token — match your Portal deployment ([`docs/DECISIONS.md`](DECISIONS.md)).
3. **Locks / publish roles:** CI must handle `namespace_locked` / forbidden publish semantics; do not assume publish always succeeds ([`docs/APOLLO_CLIENT_HARDENED_PLAYBOOK.md`](APOLLO_CLIENT_HARDENED_PLAYBOOK.md)).
4. **Version pin:** document supported Apollo portal + config service ([`docs/SERVER_VERSION.md`](SERVER_VERSION.md) if present).
5. **Run the live script** in staging with the same env vars Planar will use.

## 4. Related docs

| Doc | Use |
|-----|-----|
| [`INTEGRATION_PLANAR.md`](INTEGRATION_PLANAR.md) | Patterns and code samples |
| [`PLAYBOOK_GAP_MATRIX.md`](PLAYBOOK_GAP_MATRIX.md) | Playbook vs implementation |
| [`DECISIONS.md`](DECISIONS.md) | Dual transport, AdminService stance, deprecation |
| [`TESTING.md`](TESTING.md) | Unit tests, coverage, optional pytest `e2e` |

After staging verification, treat **“replace most Apollo HTTP glue”** as the default recommendation; keep **policy and identity** in Planar behind a narrow interface.
