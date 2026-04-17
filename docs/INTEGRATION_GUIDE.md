# Integration guide — production patterns

**Audience:** backend engineers wiring this client into a long-running service or CI job.  
**Prerequisite:** read [**GETTING_STARTED.md**](GETTING_STARTED.md) first (install, env vars, first successful request).  
**API details:** [**API_REFERENCE.md**](API_REFERENCE.md).

---

## 1) Read-only integration (runtime services)

Use when the process must **never** mutate Apollo (microservices, workers, web API handlers).

```python
from apollo_client import ApolloClient, from_env

cfg = from_env()
with ApolloClient(cfg) as client:
    merged = client.fetch_merged(["backend", "common", "application"])
```

**Operational tips:**

- Put **multiple** entries in **`base_urls`** if you run Config Service HA pairs (failover is sequential per [CONFIG_SERVICE_CONTRACT.md](CONFIG_SERVICE_CONTRACT.md)).
- Keep **`verify_tls=True`** outside local dev.
- If you only need playbook naming, swap in **`ApolloRuntimeClient`** (same config) — see GETTING_STARTED.

---

## 2) Provisioning / CI (OpenAPI writes)

Use when Terraform/CI/bootstrap creates namespaces, keys, or releases.

```python
from apollo_client import ApolloOpenAPIClient, from_env

cfg = from_env()  # set APOLLO_OPENAPI_URL + APOLLO_TOKEN (+ APOLLO_PORTAL_ENV for env routes)
with ApolloOpenAPIClient(cfg) as api:
    api.create_cluster("myapp", "production")
    api.create_namespace("myapp", "production", "backend", "properties")
    api.create_or_update_item(
        "myapp", "production", "backend", "KEY", "value",
        created_by="ci",
    )
    api.release_namespace(
        "myapp", "production", "backend",
        "release-1",
        "CI deploy",
        released_by="ci",
    )
```

**Idempotent alternative (recommended for repeated pipelines):** use **`ApolloAdminClient.ensure_namespace`**, **`ensure_namespace_items`**, and **`dry_run_reconcile`** so second runs report **`unchanged`** where possible — see GETTING_STARTED section 7.

---

## 3) Error handling pattern

```python
from apollo_client import ApolloApiError, ApolloTransportError

try:
    ...
except ApolloApiError as exc:
    # HTTP-level failure from Apollo — safe for logs: no raw tokens in str(exc)
    status = exc.context.get("status_code")
    operation = exc.context.get("operation")
    ...
except ApolloTransportError as exc:
    # network / TLS / timeout
    ...
```

Map **`status_code`** to retry policy in **your** job runner (the client already retries **GET** for selected 5xx/429 on Config Service reads).

---

## 4) Configuration ownership

| Own in your app | Own in `ApolloClientConfig` |
|-----------------|---------------------------|
| Which namespaces to merge, skip-empty rules, coercion | Base URLs, timeouts, TLS, tokens |
| Feature-flag semantics beyond string→bool | Retry counts, optional Portal overrides |
| Secrets injection from vault | Optional `token_provider` for split creds |

---

## 5) Security checklist

- Do **not** log **`Authorization`** headers or full Apollo error bodies; use **`exc.context`** / redacted **`exc.details`**.
- Rotate Portal tokens; use **least privilege** consumer where possible.
- Prefer **separate** tokens per environment (different env vars in prod vs staging).
- For CI, prefer **`dry_run_reconcile`** + human approval or gated **`apply_plan`** over blind writes.

---

## 6) Observability

- Every failed HTTP path attaches an **`operation`** string (e.g. `get_config`, `release_namespace`) on **`ApolloApiError.context`**.
- Optional **`metrics_hook`** on **`ApolloClientConfig`** receives `(operation, elapsed_seconds, success, http_status_or_none)` for metrics sinks.
- Optional **`correlation_header_name`** + **`correlation_id_supplier`** join distributed traces.

Details: [DECISIONS.md](DECISIONS.md).

---

## 7) Related documents

| Topic | Doc |
|-------|-----|
| Step-by-step first integration | [GETTING_STARTED.md](GETTING_STARTED.md) |
| HTTP read contract | [CONFIG_SERVICE_CONTRACT.md](CONFIG_SERVICE_CONTRACT.md) |
| HTTP write contract | [OPENAPI_CONTRACT.md](OPENAPI_CONTRACT.md) |
| Decisions / dual transport | [DECISIONS.md](DECISIONS.md) |
| Live verification script | [PLANAR_SDK_VERIFICATION.md](PLANAR_SDK_VERIFICATION.md) |
| Tests | [TESTING.md](TESTING.md) |
