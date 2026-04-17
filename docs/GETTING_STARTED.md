# Getting started — integrate `apollo-config-client` without reading source code

**Package:** PyPI distribution name `apollo-config-client`, import name `apollo_client`.  
**Python:** 3.11 or newer.  
**This guide:** copy-paste steps, environment variables, and when to use which client. You do **not** need to open the repository’s Python files to integrate.

---

## 1. What you are integrating (two servers)

| Piece | What it is | Typical URL env var |
|-------|------------|---------------------|
| **Config Service** | Serves runtime config to apps (`GET /configs/...`) | `APOLLO_CONFIG_URL` |
| **Portal OpenAPI** | Manages apps, namespaces, keys, releases (HTTP API) | `APOLLO_OPENAPI_URL` |

Your app almost always needs **Config Service** for reads. You need **Portal** only if you create or change config from code (CI, bootstrap, admin tools).

---

## 2. Install the library

### Option A — Editable (local clone, best for development)

From the repository root:

```bash
cd python
python3.11 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

### Option B — Install from Git tag (CI or servers)

Replace `v0.3.0` with the tag you pin:

```bash
pip install "apollo-config-client @ git+https://github.com/Aggroso/Apollo-client.git@v0.3.0#subdirectory=python"
```

### Option C — Monorepo dependency

If this repo is vendored next to your app:

```bash
pip install -e "./path/to/Apollo-client/python[dev]"
```

**Verify install:**

```bash
python -c "import apollo_client; print(apollo_client.__version__)"
```

You should see `0.3.0` (or the version you installed).

---

## 3. Environment variables (complete list)

These are read by **`from_env()`** and **`from_env_openapi_required()`** in [`config_env.py`](../python/src/apollo_client/config_env.py). You can instead build **`ApolloClientConfig`** in code (see section 6).

| Variable | Required for | Meaning |
|----------|----------------|---------|
| `APOLLO_CONFIG_URL` | **Always** (for `from_env`) | Base URL of Config Service, no trailing path (e.g. `http://apollo-config:8080`). |
| `APOLLO_APP_ID` | **Always** | Apollo application id (`appId` in URLs). |
| `APOLLO_CLUSTER` | No | Cluster name; default **`default`** if unset or empty. |
| `APOLLO_TOKEN` | Depends on deployment | Sent as **Bearer** on Config Service if set; also used for Portal when `openapi_token` is not set separately. |
| `APOLLO_OPENAPI_URL` | OpenAPI / admin / CLI | Portal base URL (e.g. `http://apollo-portal:8070`). Omit for **read-only** apps. |
| `APOLLO_PORTAL_ENV` | **Env-prefixed Portal APIs** | Logical environment label (`DEV`, `UAT`, …). Required for **`ApolloAdminClient`**, **`dry_run_reconcile`**, **`list_items_paged`**, **`get_namespace_lock`**, **`rollback_release`** on env paths. See [OPENAPI_CONTRACT.md](OPENAPI_CONTRACT.md). |

**Not used by this library:** `APOLLO_ENV` (if you see it in older notes, ignore it here—use **`APOLLO_PORTAL_ENV`** for Portal env routes.)

**Optional (advanced, manual `ApolloClientConfig` only unless you wire env yourself):** correlation id header, metrics hook, separate Portal timeouts, `openapi_authorization_bearer=False` for raw token header, `openapi_use_legacy_paths=True` for non-env URLs. See [API_REFERENCE.md](API_REFERENCE.md) and [DECISIONS.md](DECISIONS.md).

---

## 4. Minimal read-only application (Config Service only)

**Goal:** load merged config at startup. **No** `APOLLO_OPENAPI_URL` required.

### Step 1 — `.env` or process env

```bash
export APOLLO_CONFIG_URL="http://localhost:8080"
export APOLLO_APP_ID="myapp"
export APOLLO_CLUSTER="default"
# export APOLLO_TOKEN="..."   # if your Config Service requires auth
```

### Step 2 — Python (facade most teams use)

```python
from apollo_client import ApolloClient, from_env

cfg = from_env()
with ApolloClient(cfg) as client:
    merged = client.fetch_merged(["application", "common"])
# merged is dict[str, str] — key → value strings
```

### Step 2 (alternative) — Playbook-style runtime client

Same env vars. Names align with the hardened playbook:

```python
from apollo_client import ApolloRuntimeClient, from_env

cfg = from_env()
with ApolloRuntimeClient(cfg) as rt:
    one = rt.get_namespace_config("application")
    merged = rt.get_merged_config(["application", "common"])
    # Optional: boolean flags from a namespace (404 if missing is OK to catch)
    try:
        flags = rt.get_feature_flags("feature-flags")
    except Exception:
        flags = {}
```

**What you get:** `one` is a **`ConfigServiceResponse`** (fields like `configurations`, `releaseKey`). See [API_REFERENCE.md](API_REFERENCE.md).

---

## 5. Portal OpenAPI (create and publish config)

**Goal:** create namespaces, set keys, release. You need **`APOLLO_OPENAPI_URL`** and usually **`APOLLO_TOKEN`**.

### 5.1 Env-prefixed Portal (recommended)

Set **`APOLLO_PORTAL_ENV`** (example: `DEV`). Paths become `/openapi/v1/envs/{env}/...`.

```bash
export APOLLO_OPENAPI_URL="http://localhost:8070"
export APOLLO_PORTAL_ENV="DEV"
export APOLLO_TOKEN="your-consumer-or-portal-token"
```

```python
from apollo_client import ApolloOpenAPIClient, from_env

cfg = from_env()  # requires APOLLO_CONFIG_URL + APOLLO_APP_ID; OpenAPI URL optional on from_env but set above
with ApolloOpenAPIClient(cfg) as api:
    api.create_namespace("myapp", "default", "application", "properties")
    api.create_or_update_item(
        "myapp", "default", "application",
        "greeting", "hello",
        created_by="my-service",
    )
    api.release_namespace(
        "myapp", "default", "application",
        "release-1",
        "Deployed from CI",
        released_by="ci-bot",
    )
```

**Publish identity:** use `released_by=` (and item `created_by` / `modified_by` where supported) so audit fields differ from the last editor when your deployment requires it. Details: [OPENAPI_CONTRACT.md](OPENAPI_CONTRACT.md).

### 5.2 Legacy paths (no `env` segment)

If your Apollo build only exposes `/openapi/v1/apps/...` without `/envs/{env}/`:

- Omit **`APOLLO_PORTAL_ENV`** and set on config: `openapi_use_legacy_paths=True` (build `ApolloClientConfig` in code), **or**
- Stay on defaults and use methods that do not require `portal_env` (many CRUD calls still work on legacy paths—confirm with your server).

When in doubt, read [OPENAPI_CONTRACT.md](OPENAPI_CONTRACT.md) and [DECISIONS.md](DECISIONS.md).

---

## 6. Building config in code (no `from_env`)

Use when settings come from your framework (e.g. Pydantic `Settings`), not from process env:

```python
from apollo_client import ApolloClientConfig, ApolloClient

cfg = ApolloClientConfig(
    app_id="myapp",
    cluster="default",
    base_urls=("http://config:8080", "http://config-backup:8080"),
    bearer_token=None,
    openapi_base_url="http://portal:8070",
    openapi_token="secret",
    portal_env="DEV",
)
with ApolloClient(cfg) as client:
    data = client.get_config("application")
```

**Notes:**

- **`base_urls`:** tuple of Config Service bases; transport tries failover on errors (see [CONFIG_SERVICE_CONTRACT.md](CONFIG_SERVICE_CONTRACT.md)).
- **`openapi_*` fields:** optional; used when you construct `ApolloOpenAPIClient` or `ApolloAdminClient` with the same `cfg`.

---

## 7. Idempotent admin (`ensure_*`, dry-run, no surprise deletes)

**Class:** `ApolloAdminClient` — safe for “run twice in CI” patterns when you use **`dry_run_reconcile`** first and understand **`ensure_namespace_items`** can remove keys not in the desired map.

### Requirements

- `openapi_base_url` set  
- **`portal_env`** set on config (e.g. via **`APOLLO_PORTAL_ENV`**)

### Example: reconcile one namespace to a desired map

```python
from apollo_client import ApolloAdminClient, from_env

cfg = from_env()
with ApolloAdminClient(cfg) as admin:
    plan = admin.dry_run_reconcile("myapp", "default", "application", {"k1": "v1", "k2": "v2"})
    # Inspect plan.would_create_items, would_update_items, would_delete_items, would_publish
    result = admin.ensure_namespace_items(
        "myapp", "default", "application",
        {"k1": "v1", "k2": "v2"},
        publish=True,
        fail_fast=True,
    )
```

**Important:** `ensure_namespace_items` compares **full** current namespace to **desired**; extra keys in Apollo may be **deleted** from the plan’s `would_delete_items`. Always run **`dry_run_reconcile`** in CI before apply, or use **`publish=False`** to write items without releasing.

**Structured results:** `MutationResult` has `created`, `updated`, `unchanged`, `errors`, `per_key`, `published_release_id`. See [API_REFERENCE.md](API_REFERENCE.md).

---

## 8. Command-line tool (`apollo-admin`)

After install, the console script **`apollo-admin`** is on your `PATH` (from `[project.scripts]`).

| Command | Purpose |
|---------|---------|
| `apollo-admin ensure-app <app_id> [--name ...]` | Create app if missing. |
| `apollo-admin ensure-namespace <app_id> <cluster> <namespace> [--format properties]` | Create namespace if missing. |
| `apollo-admin sync-items <app_id> <cluster> <namespace> <json_file> [--dry-run] [--no-publish]` | Reconcile keys from a JSON object file. |
| `apollo-admin publish <app_id> <cluster> <namespace> <release_title> [--comment ...] [--released-by ...]` | Publish release. |
| `apollo-admin rollback <release_id> [--operator ...]` | Rollback (`APOLLO_OPERATOR` env default). |

**Env:** same as **`from_env_openapi_required()`** — you need **`APOLLO_OPENAPI_URL`**, **`APOLLO_APP_ID`**, **`APOLLO_CONFIG_URL`**, and for env routes **`APOLLO_PORTAL_ENV`**.

**Exit codes:** `0` success; `2` errors printed (see JSON stderr/stdout patterns in your wrapper).

---

## 9. Optional: split tokens (`StaticTokenProvider`)

If Config Service and Portal use **different** credentials, build config with a provider instead of a single `APOLLO_TOKEN` (advanced):

```python
from apollo_client import ApolloClientConfig, StaticTokenProvider

cfg = ApolloClientConfig(
    app_id="myapp",
    cluster="default",
    base_urls=("http://cfg:8080",),
    token_provider=StaticTokenProvider(config_service="cfg-token", portal="portal-token"),
    openapi_base_url="http://portal:8070",
    portal_env="DEV",
)
```

For refreshable Portal tokens, see **`RefreshingPortalTokenProvider`** in [API_REFERENCE.md](API_REFERENCE.md).

---

## 10. Errors (what to catch)

| Exception | When |
|-----------|------|
| `ApolloApiError` | HTTP 4xx/5xx from Config Service or Portal. Use **`exc.context`** (`operation`, `status_code`, …) and **`exc.details`** (redacted body snippet). |
| `ApolloTransportError` | Network, TLS, timeouts. |
| `ApolloValidationError` | Bad JSON / unexpected shape. |
| `ApolloClientError` | Base class for all of the above. |

Pattern:

```python
from apollo_client import ApolloApiError, ApolloTransportError

try:
    ...
except ApolloApiError as exc:
    if exc.context.get("status_code") == 404:
        ...
    raise
except ApolloTransportError:
    ...
```

More: [ERROR_CODE_CATALOG.md](ERROR_CODE_CATALOG.md).

---

## 11. Validate your deployment (live script)

Run the full-stack verification script from `python/`:

```bash
cd python
PYTHONPATH=src python scripts/live_full_stack_scenario.py
```

Optional writes: `... --write-smoke` (non-prod only).  
Details: [PLANAR_SDK_VERIFICATION.md](PLANAR_SDK_VERIFICATION.md), [TESTING.md](TESTING.md).

---

## 12. What this library does **not** do

Keep these in **your** application:

- Choosing **which** namespaces to merge and in **what** order (product policy).
- Pydantic **`Settings`** / `.env` loading (you may wrap `from_env()`).
- Keycloak / Portal **login** flows (OIDC).
- **Docker Compose service names** — you pass resolved URLs.

See [README.md](../README.md) and [PROJECT_PLAN.md](PROJECT_PLAN.md).

---

## 13. Document map (read in this order)

| Order | Doc | Why |
|-------|-----|-----|
| 1 | **This file** | Install + env + first code |
| 2 | [API_REFERENCE.md](API_REFERENCE.md) | Every public class and method |
| 3 | [CONFIG_SERVICE_CONTRACT.md](CONFIG_SERVICE_CONTRACT.md) | Read HTTP behavior |
| 4 | [OPENAPI_CONTRACT.md](OPENAPI_CONTRACT.md) | Write HTTP behavior, env vs legacy |
| 5 | [INTEGRATION_GUIDE.md](INTEGRATION_GUIDE.md) | Production patterns |
| 6 | [DECISIONS.md](DECISIONS.md) | Dual transport, deprecation, AdminService stance |
| 7 | [UPGRADING.md](UPGRADING.md) | Version upgrades |
| 8 | [TESTING.md](TESTING.md) | pytest, coverage, e2e marker |

Planar-specific: [INTEGRATION_PLANAR.md](INTEGRATION_PLANAR.md), [PLANAR_SDK_VERIFICATION.md](PLANAR_SDK_VERIFICATION.md).

---

## 14. Troubleshooting

| Symptom | Likely cause | Fix |
|---------|----------------|-----|
| `ValueError: missing required environment variable: APOLLO_CONFIG_URL` | `from_env()` without required vars | Set `APOLLO_CONFIG_URL` and `APOLLO_APP_ID`. |
| `ValueError: APOLLO_OPENAPI_URL is required` | `from_env_openapi_required()` or CLI without Portal URL | Set `APOLLO_OPENAPI_URL`. |
| `dry_run_reconcile requires portal_env` | Admin env APIs | Set **`APOLLO_PORTAL_ENV`** on config. |
| `get_namespace_lock requires portal_env` | Lock API is env-scoped | Set **`APOLLO_PORTAL_ENV`** or pass `env=` on the method. |
| 401/403 from Portal | Wrong token or header mode | Try `openapi_authorization_bearer=False` if deployment expects raw token ([OPENAPI_CONTRACT.md](OPENAPI_CONTRACT.md)). |
| SSL errors | Corporate proxy / dev certs | Only for local dev: understand risk of `verify_tls=False` on **`ApolloClientConfig`** (document in your runbook). |

---

*Last reviewed with package version **0.3.0**.*
