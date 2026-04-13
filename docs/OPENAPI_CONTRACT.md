# OpenAPI write contract

This document describes the OpenAPI write surface implemented by `ApolloOpenAPIClient`.

## Base path

- Prefix: `/openapi/v1/*`
- Base URL: `openapi_base_url` or `APOLLO_OPENAPI_URL`
- Auth: optional token via `openapi_token`/`APOLLO_TOKEN` (sent in `Authorization: Bearer <token>`).

## Supported resource methods

- Apps: `create_app`, `get_app`, `list_apps`, `delete_app`
- Clusters: `create_cluster`, `get_cluster`, `list_clusters`, `delete_cluster`
- Namespaces: `create_namespace`, `get_namespace`, `list_namespaces`, `delete_namespace`
- Items: `get_item`, `create_item`, `update_item`, `delete_item`, `create_or_update_item`
- Releases: `release_namespace`
- Tokens: `create_token`, `list_tokens`, `revoke_token`

## Error behavior

- HTTP `>=400`: `ApolloApiError` with redacted `details` and context.
- Non-JSON or invalid JSON type: `ApolloValidationError`.
- Transport failures: `ApolloTransportError`.

## Retry behavior

- Retries are idempotent-only by default (`GET`, `HEAD`, `OPTIONS`).
- Non-idempotent methods (`POST`, `PUT`, `DELETE`) do not auto-retry unless explicitly overridden by caller behavior.

## Non-goals

- OpenAPI schema drift checks are deferred to a later phase.
- This module does not manage app-side settings lifecycle or frontend policy flags.
