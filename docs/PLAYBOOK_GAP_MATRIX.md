# Playbook vs `apollo_client` gap matrix

Cross-reference: [APOLLO_CLIENT_HARDENED_PLAYBOOK.md](./APOLLO_CLIENT_HARDENED_PLAYBOOK.md), [PROJECT_PLAN.md](./PROJECT_PLAN.md), [DECISIONS.md](./DECISIONS.md).  
**Onboarding (no source required):** [GETTING_STARTED.md](./GETTING_STARTED.md).

Legend: **Done**, **Partial**, **Planned**, **Out of scope** (core library), **Gated** (deployment-specific / super-admin).

_Last reviewed: package **0.3.0**._

## Read methods

| Playbook method | Status | Notes |
|-----------------|--------|-------|
| `get_namespace_config` | **Done** | `ApolloRuntimeClient.get_namespace_config`, `ApolloClient.get_config`, `get_config()` |
| `get_merged_config` | **Done** | `ApolloRuntimeClient.get_merged_config`, `ApolloClient.fetch_merged`, `fetch_merged()` |
| `get_feature_flags` | **Done** | `ApolloRuntimeClient.get_feature_flags` (namespace default `feature-flags`) |

## Admin / provision (ensure-style)

| Playbook method | Status | Notes |
|-----------------|--------|-------|
| `ensure_app` | **Done** | `ApolloAdminClient.ensure_app` |
| `ensure_namespace` | **Done** | `ApolloAdminClient.ensure_namespace` |
| `ensure_cluster` | **Partial** | use `ApolloOpenAPIClient.create_cluster` + app logic; no `ensure_cluster` helper yet |
| `ensure_namespace_items` | **Done** | `ApolloAdminClient.ensure_namespace_items` (full-namespace reconcile; review `would_delete`) |
| `publish_namespace` / conditional publish | **Done** | `release_namespace`; `ensure_namespace_items(..., publish=True/False)`; `released_by` on env path |
| `get_latest_release` | **Done** | `get_latest_active_release` |
| `rollback_release` | **Done** | `rollback_release` (env path + `operator`) |
| `get_namespace_lock` | **Done** | env path |
| `list_items_paged` | **Done** | env path, page/size |
| Gray / merge gray | **Gated** | deployment-specific |
| Consumer / role APIs | **Gated** | super-admin; verify before exposing |
| `ensure_oidc_wiring` | **Out of scope** | per PROJECT_PLAN; app or extension package |

## Validation / reconcile

| Playbook method | Status | Notes |
|-----------------|--------|-------|
| `verify_app_contract` | **Planned** | no dedicated helper |
| `dry_run_reconcile` | **Done** | `ApolloAdminClient.dry_run_reconcile` |
| `apply_plan` | **Done** | `ApolloAdminClient.apply_plan` |

## Infra deliverables

| Item | Status |
|------|--------|
| `ApolloRuntimeClient` | **Done** |
| `ApolloAdminClient` | **Done** |
| `ApolloTokenProvider` / refresh | **Done** |
| `apollo-admin` CLI | **Done** (minimal) |
