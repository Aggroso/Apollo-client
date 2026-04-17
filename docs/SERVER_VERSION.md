# Supported Apollo server versions

This client is tested primarily against **mocked HTTP** (respx). For production use, validate behavior against your **actual** Portal and Config Service builds.

**Validate your stack without reading source:** run the live script from [**PLANAR_SDK_VERIFICATION.md**](PLANAR_SDK_VERIFICATION.md) / [**GETTING_STARTED.md**](GETTING_STARTED.md) §11.

## Documented contract source

- OpenAPI behavior is aligned with [apolloconfig/apollo — Open API platform (English)](https://github.com/apolloconfig/apollo/blob/master/docs/en/portal/apollo-open-api-platform.md) (paths under `/openapi/v1/envs/{env}/...` for namespace items, releases, lock, pagination, rollback).
- **Pagination** for items is documented as requiring Portal **≥ 2.1.0** in upstream docs.

## Minimum version policy (this repo)

Until CI runs against a pinned Apollo container matrix, we state:

- **Supported matrix = documented versions only** — no runtime capability probe is required for a passing default test suite.
- Consumers MUST verify **lock**, **releasedBy vs editor**, and **rollback** (`PUT` + `operator` query) against their deployment.

## Capability detection (optional future work)

An optional probe (e.g. `GET` a cheap OpenAPI endpoint and interpret 404 vs 200) may be added later; it is **not** part of the default library contract today.
