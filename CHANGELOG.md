# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.3.0] - 2026-04-18

### Added

- `ApolloRuntimeClient` — playbook-aligned read methods (`get_namespace_config`, `get_merged_config`, `get_feature_flags`).
- `ApolloAdminClient` — `ensure_app`, `ensure_namespace`, `ensure_namespace_items`, `dry_run_reconcile`, `apply_plan`; Portal env helpers (lock, paged items, latest release, rollback).
- `ApolloTokenProvider`, `StaticTokenProvider`, `RefreshingPortalTokenProvider` — split or refreshable tokens.
- `apollo-admin` CLI entry point (`ensure-app`, `ensure-namespace`, `sync-items`, `publish`, `rollback`).
- Extended `ApolloClientConfig` — `portal_env`, Portal-only timeouts/retries, `openapi_authorization_bearer`, `openapi_use_legacy_paths`, correlation id + metrics hook, `token_provider`.
- OpenAPI env-prefixed routes, lock, pagination, rollback, `releasedBy` / editor fields on env item APIs.
- Docs: `GETTING_STARTED.md`, `PLANAR_SDK_VERIFICATION.md`, `PLAYBOOK_GAP_MATRIX.md`, `SERVER_VERSION.md`, `ERROR_CODE_CATALOG.md`, hardened playbook alignment; live script `python/scripts/live_full_stack_scenario.py`.

### Changed

- README and contract docs updated for **0.3.0** and `APOLLO_PORTAL_ENV` (replacing informal `APOLLO_ENV` references in docs).

## [0.2.0] - 2026-04-13

### Added

- `from_env()` and `from_env_openapi_required()` for env-based setup.
- `ApolloOpenAPIClient` and OpenAPI CRUD methods for apps, clusters, namespaces, items, releases, and tokens.
- Generic `Transport.request_path()` for non-GET methods and OpenAPI base override.
- OpenAPI test coverage with mocked HTTP and facade tests.
- OpenAPI contract doc: `docs/OPENAPI_CONTRACT.md`.

## [0.1.0] - 2026-04-10

### Added

- Sync `httpx` transport with configurable timeouts, TLS verify, optional Bearer token, and GET retries for `429` / `502` / `503` / `504`.
- Multi-base URL failover for transport errors and exhausted retries (see `docs/CONFIG_SERVICE_CONTRACT.md`).
- `get_config` — `GET /configs/{appId}/{cluster}/{namespace}` with Pydantic `ConfigServiceResponse`.
- `fetch_merged` — ordered namespace merge (fail-fast).
- `parse_feature_flags` — string values to booleans.
- `redact_sensitive` for exception details and JSON snippets.
- Typed errors: `ApolloTransportError`, `ApolloApiError`, `ApolloValidationError`.
- Documentation: config contract, Planar integration notes, testing guide.
- Test suite with `respx`, `pytest-cov` (100% line coverage target on `apollo_client`), optional `@pytest.mark.e2e` tests.

[0.1.0]: https://github.com/Aggroso/Apollo-client/releases/tag/v0.1.0

[0.2.0]: https://github.com/Aggroso/Apollo-client/releases/tag/v0.2.0

[0.3.0]: https://github.com/Aggroso/Apollo-client/releases/tag/v0.3.0
