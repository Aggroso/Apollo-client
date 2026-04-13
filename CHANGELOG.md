# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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
