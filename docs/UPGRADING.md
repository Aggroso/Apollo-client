# Upgrade Guide

## Upgrade to 0.2.0

Version `0.2.0` adds OpenAPI CRUD and env-based setup while keeping existing read APIs compatible.

### New APIs

- `from_env()`
- `from_env_openapi_required()`
- `ApolloOpenAPIClient`
- OpenAPI CRUD method set

### Behavior notes

- `ApolloClient` read-path API remains compatible with `0.1.x`.
- `Transport` now supports generic method requests internally.
- Non-idempotent write operations are not automatically retried.

### Migration examples

#### Old (0.1.x)

```python
from apollo_client import ApolloClient, ApolloClientConfig

cfg = ApolloClientConfig(app_id="myapp", cluster="default", base_urls=("http://cfg",))
with ApolloClient(cfg) as c:
    data = c.fetch_merged(["application"])
```

#### New optional (0.2.0)

```python
from apollo_client import from_env, ApolloOpenAPIClient

cfg = from_env(require_openapi=True)
with ApolloOpenAPIClient(cfg) as api:
    api.create_or_update_item("myapp", "default", "application", "K", "V")
```

### Upgrade checklist

- [ ] Confirm environment variables are set for your use case.
- [ ] Keep existing read tests and add write-surface tests if adopting OpenAPI.
- [ ] Review token handling and redaction requirements in logs.
