# Integration Guide

This guide covers common integration patterns for backend services and deployment automation.

## 1) Read-only integration

```python
from apollo_client import from_env, ApolloClient

config = from_env()
with ApolloClient(config) as client:
    merged = client.fetch_merged(["backend", "common", "application"])
```

When to use this mode:
- Runtime config consumption
- Services that should not mutate Apollo state

## 2) Provisioning/ops integration (OpenAPI)

```python
from apollo_client import from_env, ApolloOpenAPIClient

config = from_env(require_openapi=True)
with ApolloOpenAPIClient(config) as api:
    api.create_cluster("myapp", "production")
    api.create_namespace("myapp", "production", "backend")
    api.create_or_update_item("myapp", "production", "backend", "KEY", "value")
    api.release_namespace("myapp", "production", "backend", "release-1")
```

When to use this mode:
- Infrastructure bootstrap
- CI/CD config publishing
- Programmatic environment setup

## 3) Error handling pattern

```python
from apollo_client import ApolloApiError, ApolloTransportError

try:
    ...
except ApolloApiError as exc:
    # HTTP-level failure from Apollo
    handle_api_error(exc.context, exc.details)
except ApolloTransportError as exc:
    # network/tls/timeout issues
    retry_or_alert(exc.context)
```

## 4) Recommended production settings

- Set multiple `base_urls` for read failover if available.
- Keep `verify_tls=True` unless local dev explicitly needs insecure mode.
- Use least-privilege OpenAPI tokens for write operations.
- Keep app-level merge/validation policy in your application layer.

## 5) Security checklist

- Do not log raw tokens.
- Rotate OpenAPI tokens periodically.
- Use separate tokens per environment where possible.
