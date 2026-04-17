# Operation names and error context codes

Stable `operation` strings appear on `ApolloClientError.context["operation"]` for logs and metrics. Add new rows whenever public APIs gain HTTP calls.

**Handling errors in apps:** see [**GETTING_STARTED.md**](GETTING_STARTED.md) §10 (which exception to catch and what is safe to log).

| operation | Meaning | Typical HTTP |
|-----------|---------|--------------|
| `get_config` | Config Service read one namespace | 200 / 4xx |
| `release_namespace` | Portal publish release for a namespace | 200 / 403 if forbidden |
| `get_namespace_lock` | Portal lock state for namespace | 200 |
| `list_items_paged` | Portal list items with pagination | 200 |
| `get_latest_active_release` | Portal latest active release for namespace | 200 / 404 |
| `rollback_release` | Portal rollback by release id | 200 / 4xx |
| `create_item` / `update_item` / `delete_item` | Portal item mutations | 200 / 4xx |

## Planned context codes (`context["code"]`)

When implemented, prefer stable machine codes (examples):

| code | When |
|------|------|
| `publish_forbidden` | Publisher cannot be same as editor (lock policy) |
| `namespace_locked` | Namespace held by another editor |
| `concurrent_modification` | Conflicting write / version conflict |
| `auth_forbidden` | 403 from Portal |

Until `code` is populated on all paths, rely on `status_code` and `operation` in `context`.
