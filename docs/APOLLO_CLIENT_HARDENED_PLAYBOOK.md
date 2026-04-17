# Apollo Client Hardened Playbook

This document is the implementation handoff for any agent building Apollo client methods to replace script-heavy bootstrap, wiring, and publish workflows.

## Mission

Move Apollo onboarding and config publication from shell scripts to secure, reusable client methods that can be used by many applications with similar stacks.

## Important: Cross-Window Agent Mode

If the Apollo-client implementation agent is running in a different Cursor window/repo and cannot read Planar files, use this document as a standalone contract.

### Standalone mode rules (no Planar access)

1. Do not depend on Planar paths or local shell scripts.
2. Implement against Apollo official OpenAPI/Portal behavior.
3. Keep all behavior idempotent (`ensure_*` style).
4. Do not use direct DB writes for normal automation paths.
5. Produce a minimal CLI that wraps SDK methods for onboarding/publish workflows.

## Current Source of Truth in This Repo (Apollo-client package)

When this **Apollo-client** repository is available, use it as the SDK contract (do not depend on Planar monorepo paths):

- **Onboarding without reading source:** [`docs/GETTING_STARTED.md`](./GETTING_STARTED.md)
- Python package: [`python/src/apollo_client/`](../python/src/apollo_client/)
- Roadmap: [`docs/PROJECT_PLAN.md`](./PROJECT_PLAN.md)
- Decisions: [`docs/DECISIONS.md`](./DECISIONS.md)
- Config Service HTTP: [`docs/CONFIG_SERVICE_CONTRACT.md`](./CONFIG_SERVICE_CONTRACT.md)
- Portal OpenAPI: [`docs/OPENAPI_CONTRACT.md`](./OPENAPI_CONTRACT.md)
- Playbook gap matrix: [`docs/PLAYBOOK_GAP_MATRIX.md`](./PLAYBOOK_GAP_MATRIX.md)
- Server/version notes: [`docs/SERVER_VERSION.md`](./SERVER_VERSION.md)
- Operation catalog: [`docs/ERROR_CODE_CATALOG.md`](./ERROR_CODE_CATALOG.md)

If you are in the **Planar** monorepo instead, its backend and `scripts/apollo/*` remain historical references until fully migrated to this SDK.

## Verified Current Reality

- Runtime Apollo client in backend is read-focused (`get_config`, `get_value`, feature flags).
- Provisioning and publish flows are still script-driven.
- At least one script entrypoint currently shells out to historical content (`git show`) and should be replaced by canonical method logic.

## Validated Findings (Code-Confirmed)

The following are confirmed in current code and should be treated as priority:

1. Apollo backend client is read-only in practice.
   - `backend/app/core/apollo_client.py` exposes read methods only (`get_config`, `get_value`, feature flag helpers).
   - There is no admin write/provisioning API in backend client code.

2. Namespace handling is app-specific in a generic-looking method.
   - `get_all_namespaces()` hardcodes Planar namespaces (`frontend`, `backend`, `common`, `feature-flags`).
   - Action: make namespaces configurable per app profile or method argument.

3. Token acquisition concern is embedded in Apollo read client.
   - `_resolve_bearer_token()` includes Keycloak token retrieval path.
   - Action: inject token provider or shared auth strategy; keep Apollo client focused on Apollo concerns.

4. Provision/publish remains script-owned.
   - Bootstrap, wiring, and publish flows are controlled by `scripts/apollo/*`.
   - Action: move to `ApolloAdminClient ensure_* + publish_*` methods; scripts become thin wrappers.

## Security Baseline (Non-Negotiable)

1. No direct DB writes for Apollo provisioning in application automation paths.
2. Use authenticated API path for admin operations (token-based identity).
3. Use least privilege credentials per app/environment.
4. Redact secrets from logs, traces, and errors.
5. Record audit metadata for every create/update/publish action.
6. Enforce deterministic, idempotent writes to avoid duplicate state.

## Upstream Apollo Research (apolloconfig/apollo)

Deep check against upstream Apollo confirms that most platform lifecycle actions can be done via API, not DB writes:

- OpenAPI docs include app, cluster, namespace, item, release, rollback, lock, and pagination operations (`docs/en/portal/apollo-open-api-platform.md`).
- OpenAPI controllers in `apollo-portal` confirm concrete endpoints and authorization guards:
  - `AppController` supports create/update/delete/list plus self-authorized app views.
  - `NamespaceController` supports app-namespace create and namespace/lock reads.
  - `ItemController` supports create/update/createIfNotExists/delete/list-by-page.
  - `ReleaseController` supports release, latest release, rollback, gray release and merge paths.
- Portal `ConsumerController` provides super-admin APIs to create consumers, generate/retrieve tokens, assign app/namespace roles.
- Upstream `scripts/openapi/bash/openapi.sh` demonstrates API-first workflow coverage for cluster/namespace/item/release operations.

Implication for this repo: direct SQL paths in `scripts/apollo/*` can be replaced for most lifecycle operations with authenticated OpenAPI + Consumer APIs.

## Required Method Surface (Target SDK)

### Read methods

- `get_namespace_config(app_id, cluster, namespace)`
- `get_merged_config(app_id, cluster, namespaces_in_order)`
- `get_feature_flags(app_id, cluster, namespace="feature-flags")`

### Admin/provision methods

- `ensure_app(app_id, app_name, owner)`
- `update_app(app_id, payload)`
- `delete_app(app_id, operator)`
- `get_app_nav_tree(app_id)`
- `find_missing_envs(app_id)`
- `list_authorized_apps()`
- `ensure_cluster(env, app_id, cluster_name, operator)`
- `ensure_namespace(app_id, cluster, namespace, format="properties")`
- `get_namespace_lock(env, app_id, cluster, namespace)`
- `get_namespace(env, app_id, cluster, namespace, fill_item_detail=True)`
- `ensure_namespace_items(app_id, cluster, namespace, key_values, mode)`
- `upsert_item(env, app_id, cluster, namespace, key, value, operator, create_if_missing=True)`
- `delete_item(env, app_id, cluster, namespace, key, operator)`
- `list_items_paged(env, app_id, cluster, namespace, page=0, size=50)`
- `publish_namespace(app_id, cluster, namespace, release_title, comment)`
- `get_latest_release(env, app_id, cluster, namespace)`
- `rollback_release(env, release_id, operator)`
- `publish_gray_release(env, app_id, cluster, namespace, branch_name, payload)`
- `merge_gray_branch(env, app_id, cluster, namespace, branch_name, payload, delete_branch=True)`
- `ensure_consumer(app_id, name, owner, org, allow_create_application=False, expires_at=None)`
- `get_consumer_token_by_app_id(app_id)`
- `assign_consumer_app_role(token, app_id)`
- `assign_consumer_namespace_roles(token, app_id, namespace, envs=None)`
- `ensure_oidc_wiring(oidc_contract)`

### Validation methods

- `verify_app_contract(app_id, expected_namespaces, expected_permissions)`
- `dry_run_reconcile(app_id, desired_state)`

### Required supporting methods (for "everything possible" integration)

- `list_apps(app_ids=None)`
- `get_app(app_id)`
- `list_env_clusters(app_id)`
- `list_namespaces(env, app_id, cluster, fill_item_detail=True)`
- `get_item(env, app_id, cluster, namespace, key)`
- `get_item_encoded(env, app_id, cluster, namespace, key_base64)`
- `update_item_encoded(env, app_id, cluster, namespace, key_base64, payload, create_if_missing=False)`
- `delete_item_encoded(env, app_id, cluster, namespace, key_base64, operator)`
- `create_app_in_env(env, app_payload, operator)`
- `delete_consumer_by_app_id(app_id)` (super-admin flow)

Each mutation method must return:

- `created`, `updated`, `unchanged`, `published_release_id`, `warnings`, `errors`

## Idempotency Contract

- `ensure_*` methods must be safe on repeated execution.
- Compare desired vs actual values before write.
- Publish only when there is meaningful change.
- Return machine-readable diff summary for operators/CI.

## API Contract Reference (Standalone Agent Must Follow)

Use Apollo OpenAPI/Portal endpoints and auth model:

- Auth header: `Authorization: <consumer_token>`
- Content type: `application/json;charset=UTF-8`
- Core paths include:
  - `/openapi/v1/apps/*`
  - `/openapi/v1/envs/{env}/apps/{appId}/clusters/*`
  - `/openapi/v1/apps/{appId}/appnamespaces`
  - `/openapi/v1/envs/{env}/apps/{appId}/clusters/{cluster}/namespaces/*`
  - `/openapi/v1/envs/{env}/apps/{appId}/clusters/{cluster}/namespaces/{namespace}/items/*`
  - `/openapi/v1/envs/{env}/apps/{appId}/clusters/{cluster}/namespaces/{namespace}/releases*`
  - `/openapi/v1/envs/{env}/releases/{releaseId}/rollback`
- Consumer/token management lives in portal consumer APIs (super-admin guarded).

## Deliverables Required From External Apollo-Client Agent

1. `ApolloAdminClient` class with all methods listed above.
2. `ApolloRuntimeClient` (read/config-focused) with merge helpers.
3. `ApolloTokenProvider` abstraction (static token + rotatable resolver).
4. CLI:
   - `apollo-admin ensure-app`
   - `apollo-admin ensure-namespace`
   - `apollo-admin sync-items`
   - `apollo-admin publish`
   - `apollo-admin rollback`
   - `apollo-admin ensure-consumer`
   - `apollo-admin assign-role`
5. Test suites:
   - unit tests for method behavior and retries
   - integration tests against local Apollo stack
   - idempotency tests (double-run no-op)
   - auth/permission negative tests (401/403/404 handling)

## Do Not Assume

- Do not assume Planar namespace names.
- Do not assume a single environment (`DEV` only).
- Do not assume item keys are plain path-safe strings (support encoded key endpoints).
- Do not assume consumer creation privileges are available to non-super-admin tokens.
- Do not assume publish and edit can always be by same operator (lock/policy constraints).

## What to Remove After Method Parity

After parity and validation, shrink/remove:

- `scripts/apollo/bootstrap_oidc.sh`
- `scripts/apollo/bootstrap_app.sh`
- `scripts/apollo/publish_configs.sh`
- `scripts/apollo/wire_oidc.sh`
- script shims that only forward to legacy logic
- Hardcoded namespace assumptions inside shared client methods once profile-driven namespace lists are implemented
- SQL-centered helper scripts once equivalent API methods are proven:
  - `scripts/apollo/ensure_apollo_portal_app.sh`
  - `scripts/apollo/ensure_apollo_portal_appnamespace.sh`
  - `scripts/apollo/ensure_apollo_namespace_delegate_roles.sh`
  - `scripts/apollo/normalize_apollo_portal_permission_env_case.sh`
  - `scripts/apollo/migrate_apollo_portal_env_permissions.sh` (retain only for one-time legacy migrations)

Retain only thin wrappers for ops convenience (`bootstrap`, `verify`).

## Planar-Specific Removal Scope After Apollo Client Parity (for Planar repo only)

Once API-first Apollo admin client methods are live and tested, Planar can remove/shrink:

- `scripts/planar/connect_runtime.sh` -> keep wrapper only (load profile + call `apollo-admin sync-app`).
- `scripts/planar/connect_planar_runtime.sh` -> remove after wrapper consolidation.
- `scripts/apps/common/connect_runtime.sh` -> replace internals with single SDK/CLI call.
- `scripts/apps/planar/connect_runtime.sh` -> wrapper only.

And from Apollo folder:

- `scripts/apollo/publish_configs.sh` and `scripts/apollo/bootstrap_oidc.sh` wrappers that currently `git show` legacy scripts should be removed once native method-backed implementation exists.

## Anti-Hallucination Rules for Agents

- Do not claim Apollo supports a method unless endpoint or client route is confirmed in repo code or official API contract.
- Do not assume all deployments are unauthenticated internally; honor optional bearer requirements.
- Do not introduce direct SQL fallback for missing API capabilities without explicit approval.
- Do not alter key naming conventions without checking existing env and namespace contracts.

## Minimum Test Matrix

1. Unit tests for each `ensure_*` method (create/update/no-op).
2. Integration tests against local Apollo stack.
3. Failure tests for auth, permission denied, and partial publish failures.
4. Regression tests for namespace merge order and feature flag parsing.
5. Security tests verifying redaction and absence of secret leakage.

## Expected Outcome

Apollo integration becomes method-first, secure, and consistent across applications; shell scripts become thin operator entrypoints instead of core business logic.
