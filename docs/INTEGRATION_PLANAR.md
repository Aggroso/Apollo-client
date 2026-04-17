# Integrating with Planar (Apollo read + write path)

This library fetches and parses Apollo Config Service data. It also provides full CRUD via OpenAPI for managing Apollo programmatically.

**First-time setup:** [GETTING_STARTED.md](GETTING_STARTED.md) (install, all env vars, read/write/admin paths — Markdown only, no source reading required).

**Staging verification and cutover:** [PLANAR_SDK_VERIFICATION.md](PLANAR_SDK_VERIFICATION.md) (live script, what to keep in Planar vs move to the SDK).

## Zero-Config Setup (Recommended)

Set environment variables and let the library auto-configure:

```bash
# .env
APOLLO_CONFIG_URL=http://apollo:8080
APOLLO_OPENAPI_URL=http://portal:8070
APOLLO_APP_ID=planar
APOLLO_CLUSTER=default
APOLLO_TOKEN=your-token-here
APOLLO_PORTAL_ENV=DEV
```

Then use `from_env()`:

```python
from apollo_client import from_env, ApolloClient

config = from_env()  # Auto-reads APOLLO_* env vars
with ApolloClient(config) as client:
    configs = client.fetch_merged(["backend", "common", "application"])
```

## Replace `ApolloConfigClient` only

1. Add dependency on `apollo-config-client` (import `apollo_client`).
2. Use `from_env()` for automatic configuration, or build manually:

```python
from apollo_client import ApolloClient, ApolloClientConfig

config = ApolloClientConfig(
    app_id=settings.APOLLO_APP_ID,
    cluster=settings.APOLLO_CLUSTER,
    base_urls=(settings.APOLLO_CONFIG_URL,),
)
with ApolloClient(config) as client:
    backend = client.get_config("backend")
    common = client.get_config("common")
    app_ns = client.get_config("application")
```

Or merged:

```python
merged = client.fetch_merged(["backend", "common", "application"])
```

Later keys overwrite earlier keys in `merged`.

## Full CRUD (Planar Project Setup)

For new Planar deployments or CI/CD automation:

```python
from apollo_client import from_env, ApolloOpenAPIClient

config = from_env()  # Reads APOLLO_* env vars
with ApolloOpenAPIClient(config) as api:
    # Create cluster if not exists
    api.create_cluster(app_id="planar", cluster="production")
    
    # Create namespaces
    for ns in ["backend", "common", "application"]:
        try:
            api.create_namespace(
                app_id="planar",
                cluster="production",
                namespace=ns,
                namespace_type="properties"
            )
        except ApolloApiError as e:
            if "already exists" in str(e):
                pass  # Ignore
            else:
                raise
    
    # Add initial configs
    api.create_or_update_item(
        app_id="planar",
        cluster="production",
        namespace="backend",
        key="database_url",
        value=settings.DATABASE_URL
    )
    
    # Release to all clients
    api.release_namespace(
        app_id="planar",
        cluster="production",
        namespace="backend",
        release_title="Initial deployment",
        release_comment="First production release"
    )
```

## Keep merge policy in `config.py`

Planar's `get_settings()` merges namespaces **`backend`**, **`common`**, **`application`** (in that order) and applies **`_SKIP_EMPTY_APOLLO_OVERWRITE`** so Apollo empty strings do not wipe critical env values.

**Recommended:** keep that logic in your app. This library returns raw string maps; your `Settings` layer applies skip-empty and coercion.

## Feature flags namespace

Use `client.get_config("feature-flags")` then `parse_feature_flags(response.configurations)` for string-to-bool parsing consistent with typical Apollo usage (`true` / `false`, case-insensitive).

## Frontend

Vite env, `VITE_APOLLO_ENABLED`, and production throw-if-empty policy remain in frontend code. A future TypeScript package would expose only fetch/merge primitives.

## Environment variables

Same as library defaults — see [**GETTING_STARTED.md**](GETTING_STARTED.md) §3. Summary:

| Variable | Required | Description |
|----------|----------|-------------|
| `APOLLO_CONFIG_URL` | Yes | Config Service base URL |
| `APOLLO_APP_ID` | Yes | Apollo app id |
| `APOLLO_CLUSTER` | No | Cluster (default `default`) |
| `APOLLO_TOKEN` | Often | Bearer / Portal token |
| `APOLLO_OPENAPI_URL` | For writes / CLI | Portal OpenAPI base URL |
| `APOLLO_PORTAL_ENV` | For env-prefixed Portal | e.g. `DEV` — admin reconcile, lock, paged items |

## References

- [GETTING_STARTED.md](GETTING_STARTED.md)
- [CONFIG_SERVICE_CONTRACT.md](CONFIG_SERVICE_CONTRACT.md)
- [DECISIONS.md](DECISIONS.md)
- [TESTING.md](TESTING.md)