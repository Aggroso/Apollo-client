# Apollo-client

Python client library for **Apollo Config Service** and **OpenAPI**: typed config responses, multi-namespace merge, full CRUD via OpenAPI, transport (timeouts/retries, multi-base failover), typed errors, redaction, and optional Bearer auth. **Merge policy and app `Settings` lifecycle stay in your application.**

**Status:** Phase 2 — Full CRUD. Version **0.2.0**.

| Doc | Description |
|-----|-------------|
| [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md) | Roadmap: Phase 0–4 and adoption summary |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Binding technical decisions |
| [docs/CONFIG_SERVICE_CONTRACT.md](docs/CONFIG_SERVICE_CONTRACT.md) | HTTP read contract |
| [docs/OPENAPI_CONTRACT.md](docs/OPENAPI_CONTRACT.md) | OpenAPI write contract |
| [docs/API_REFERENCE.md](docs/API_REFERENCE.md) | Public API reference |
| [docs/INTEGRATION_GUIDE.md](docs/INTEGRATION_GUIDE.md) | Backend/ops integration patterns |
| [docs/UPGRADING.md](docs/UPGRADING.md) | Version upgrade notes |
| [docs/INTEGRATION_PLANAR.md](docs/INTEGRATION_PLANAR.md) | How to align with Planar backend patterns |
| [docs/TESTING.md](docs/TESTING.md) | Tests, coverage, optional E2E |
| [CHANGELOG.md](CHANGELOG.md) | Release notes |

**Distribution name (PyPI):** `apollo-config-client`  
**Import package:** `apollo_client`

## Install

Install from Git tag (recommended until PyPI publish):

```bash
pip install "apollo-config-client @ git+https://github.com/Aggroso/Apollo-client.git@v0.2.0#subdirectory=python"
```

Or install in editable mode for local development.

From the repo root:

```bash
cd python
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Or editable from root: `pip install -e "./python[dev]"`.

## Quick start (zero-config)

**Recommended for inexperienced developers** — just set environment variables:

```bash
# .env
APOLLO_CONFIG_URL=http://localhost:8080
APOLLO_OPENAPI_URL=http://localhost:8070
APOLLO_APP_ID=myapp
APOLLO_CLUSTER=default
APOLLO_TOKEN=your-token-here
```

Then 3 lines to connect:

```python
from apollo_client import from_env, ApolloClient

config = from_env()  # Auto-reads APOLLO_* env vars
with ApolloClient(config) as client:
    configs = client.fetch_merged(["backend", "common", "application"])
```

## Read configs (ConfigService)

```python
from apollo_client import ApolloClient, ApolloClientConfig

config = ApolloClientConfig(
    app_id="myapp",
    cluster="default",
    base_urls=("http://localhost:8080",),
    bearer_token=None,  # optional
)
with ApolloClient(config) as client:
    ns = client.get_config("application")
    print(ns.configurations)
    merged = client.fetch_merged(["backend", "common", "application"])
```

## Full CRUD (OpenAPI)

Create apps, clusters, namespaces, and release configs:

```python
from apollo_client import from_env, ApolloOpenAPIClient

config = from_env()
with ApolloOpenAPIClient(config) as api:
    # Create a cluster
    api.create_cluster(app_id="myapp", cluster="production")
    
    # Create a namespace
    api.create_namespace(
        app_id="myapp",
        cluster="production",
        namespace="config",
        namespace_type="properties"
    )
    
    # Add config items
    api.create_or_update_item(
        app_id="myapp",
        cluster="production",
        namespace="config",
        key="database_url",
        value="postgresql://localhost:5432/mydb"
    )
    
    # Release to clients
    api.release_namespace(
        app_id="myapp",
        cluster="production",
        namespace="config",
        release_title="Initial release",
        release_comment="First deployment"
    )
```

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `APOLLO_CONFIG_URL` | Yes | ConfigService base URL (e.g. `http://localhost:8080`) |
| `APOLLO_OPENAPI_URL` | No | Portal OpenAPI base URL (e.g. `http://localhost:8070`) |
| `APOLLO_APP_ID` | Yes | Apollo app/project ID |
| `APOLLO_CLUSTER` | No | Cluster name (default: `default`) |
| `APOLLO_TOKEN` | No | OpenAPI token for write operations |
| `APOLLO_ENV` | No | Environment (default: `dev`) |


## Developer documentation

- Start with [docs/API_REFERENCE.md](docs/API_REFERENCE.md) for callable surfaces.
- Use [docs/INTEGRATION_GUIDE.md](docs/INTEGRATION_GUIDE.md) for production integration patterns.
- Check [docs/UPGRADING.md](docs/UPGRADING.md) before version upgrades.

## Tests and coverage

```bash
cd python && source .venv/bin/activate
pytest -q
pytest -q --cov=apollo_client --cov-branch --cov-report=term-missing --cov-fail-under=100
pytest -q -m e2e   # optional; set APOLLO_E2E_BASE_URL
```

Details: [docs/TESTING.md](docs/TESTING.md).

## Out of scope (do not expect this library to provide)

1. **Pydantic `Settings` lifecycle** — loading `.env`, production secret validation, `model_validator`, and `_apply_ollama_local_env_overrides` are **application** concerns unless you ship a **separate optional** `planar_settings_bridge` with a big disclaimer.

2. **Vite `import.meta.env` and `APOLLO_ENABLED` policy** — frontend policy stays in the app; the library supplies fetch + merge primitives only.

3. **Keycloak OIDC login for Apollo Portal** — operational; not part of Config Service client.

4. **Docker Compose service discovery** — the library accepts base URLs; it does not pick `http://apollo-configservice:8080` vs `http://localhost:8180` unless you configure them.

## TypeScript

See [typescript/README.md](typescript/README.md) — deferred until after the Python client is complete.

## Further reading

- [docs/REFERENCES.md](docs/REFERENCES.md)