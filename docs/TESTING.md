# Testing and coverage

**Application developers** validating their deployment should read [**GETTING_STARTED.md**](GETTING_STARTED.md) §11 (live script) and [**PLANAR_SDK_VERIFICATION.md**](PLANAR_SDK_VERIFICATION.md). This page is for **contributors** running the automated suite.

## Layout

- **Unit tests** — pure logic: models, config validation, redaction, feature-flag parsing, URL joining behavior (via transport tests).
- **Integration tests** — [respx](https://github.com/lundberg/respx) mocks `httpx` for full stack: transport, raw `get_config`, `fetch_merged`, `ApolloClient`.
- **OpenAPI tests** — resource CRUD calls through `ApolloOpenAPIClient` (apps, clusters, namespaces, items, releases, tokens) with mocked HTTP.
- **Optional E2E** — `@pytest.mark.e2e` tests against a real Config Service when `APOLLO_E2E_BASE_URL` is set. Not run in default CI.
- **Live full-stack script** — [`python/scripts/live_full_stack_scenario.py`](../python/scripts/live_full_stack_scenario.py) runs Config Service + Portal reads and optional idempotent writes in one process (see [`PLANAR_SDK_VERIFICATION.md`](PLANAR_SDK_VERIFICATION.md)).

## Commands

From [`python/`](../python/):

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
pytest -q --cov=apollo_client --cov-branch --cov-report=term-missing --cov-fail-under=100
pytest -q -m e2e   # optional; requires APOLLO_E2E_BASE_URL
```

Default `pytest` (via `pyproject.toml` `addopts`) excludes `e2e` tests.

## Coverage policy

- **Goal:** 100% line coverage of the `apollo_client` package with branch coverage enabled.
- **Pragmas:** Only `# pragma: no cover` for genuinely defensive or unreachable paths, documented inline or here. The transport layer includes one defensive branch after all bases are exhausted.

## CI

GitHub Actions runs Ruff and pytest with the coverage gate on Python 3.11–3.13. E2E is not part of that workflow.
