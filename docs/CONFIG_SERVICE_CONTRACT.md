# Config Service HTTP contract (read path)

This document describes the **read** API the Python client implements. It matches the shape used by [apolloconfig/apollo](https://github.com/apolloconfig/apollo) Config Service deployments and the Planar integration path (`GET .../configs/...`).

**Using this client:** you do not need to read the Python implementation if you follow [**GETTING_STARTED.md**](GETTING_STARTED.md) (how to set `APOLLO_CONFIG_URL`, call `ApolloClient` / `ApolloRuntimeClient`, and handle errors).

## Request

- **Method:** `GET`
- **Path:** `/configs/{appId}/{cluster}/{namespace}`
- **Path parameters:**
  - `appId` — application id (URL-encoded as needed)
  - `cluster` — cluster name
  - `namespace` — namespace name (e.g. `application`, `backend`, `common`, `feature-flags`)

No query parameters are required for the minimal read contract.

## Success response

- **Status:** `2xx` (typically `200`)
- **Body:** JSON object with at least:

| Field | Type | Notes |
|-------|------|--------|
| `appId` | string | |
| `cluster` | string | |
| `namespaceName` | string | |
| `configurations` | object | Map of string key to string value. If missing or JSON `null`, clients treat as `{}`. Non-string values may be coerced to string by the client. |
| `releaseKey` | string or null | Optional; may be used for cache busting. |

Unknown top-level fields are ignored by the client model.

## Error responses

- **4xx / 5xx:** The client raises `ApolloApiError` with `context["status_code"]` and redacted `details` (truncated body snippet).
- **Retryable status codes (client-side retries before surfacing):** `429`, `502`, `503`, `504` — retried only for `GET`, with exponential backoff and a max attempt count. After retries, the last response is returned to the caller for error handling.
- **Not retried:** `401`, `403`, `404`, other `4xx` (except `429`), and most `5xx` outside the list above (e.g. `500` is not retried by default).

## Invalid body

- Non-JSON body → `ApolloValidationError`
- JSON that is not an object → `ApolloValidationError`
- JSON that fails Pydantic validation → `ApolloValidationError`

## Multi-base URL failover

If `ApolloClientConfig.base_urls` lists more than one absolute base URL:

1. The client tries bases **in order**.
2. **Connection / read timeouts and transport errors:** after exhausting retries on the current base, the client tries the **next** base.
3. **HTTP `404` / `401` / other non-retryable responses:** returned immediately **without** trying the next base (same path is assumed not to vary by mirror for these codes).

## Out of scope

- Admin / Portal write APIs, long-poll notifications, and OpenAPI drift checks are not part of this contract document. See [REFERENCES.md](REFERENCES.md).
