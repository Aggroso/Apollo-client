# References

Curated links for contributors implementing or extending this client.

**New integrators (including Planar):** start with [**GETTING_STARTED.md**](GETTING_STARTED.md) — you can complete a first integration using Markdown only; then use [**API_REFERENCE.md**](API_REFERENCE.md) for exact signatures.

The **Planar** integration contract (URLs, namespaces, merge rules) also lives in your product docs and [`DECISIONS.md`](DECISIONS.md).

## Apollo (upstream)

- [apolloconfig/apollo](https://github.com/apolloconfig/apollo) — Config Service, Admin Service, Portal (Java/Spring).
- [apolloconfig/apollo-openapi](https://github.com/apolloconfig/apollo-openapi) — OpenAPI artifacts; optional future schema/drift tests (not MVP).

## Python stack

- [encode/httpx](https://www.python-httpx.org/) — HTTP client (sync and async).
- [pydantic/pydantic](https://github.com/pydantic/pydantic) — v2 models for responses.

## SDK layering (pattern)

- [Aggroso/keycloak-client](https://github.com/Aggroso/keycloak-client) — layered client pattern referenced in the product specification (`config`, transport, `raw/*`, `services/*`, typed errors).

## Testing and quality

- [pytest](https://pytest.org/) — test runner.
- [pytest-cov](https://pytest-cov.readthedocs.io/) — coverage reporting and `--cov-fail-under`.
- [respx](https://github.com/lundberg/respx) — mock HTTPX requests in tests.
- [Keep a Changelog](https://keepachangelog.com/) — changelog format ([`CHANGELOG.md`](../CHANGELOG.md)).

See [`TESTING.md`](TESTING.md) for commands, markers (`e2e`), and coverage policy.
