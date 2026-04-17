#!/usr/bin/env python3
"""End-to-end live verification: Config Service reads, optional Portal reads, optional admin writes.

Run from the ``python/`` directory (after ``pip install -e ".[dev]"``)::

    PYTHONPATH=src python scripts/live_full_stack_scenario.py
    PYTHONPATH=src python scripts/live_full_stack_scenario.py --write-smoke

Environment (see docs/PLANAR_SDK_VERIFICATION.md):

- **Required:** ``APOLLO_CONFIG_URL``, ``APOLLO_APP_ID``
- **Common:** ``APOLLO_CLUSTER`` (default ``default``), ``APOLLO_TOKEN``
- **Portal:** ``APOLLO_OPENAPI_URL``, ``APOLLO_PORTAL_ENV`` (for env-prefixed APIs)
- **Tuning:** ``APOLLO_VERIFY_NAMESPACE`` (default ``application``),
  ``APOLLO_VERIFY_MERGE_NAMESPACES`` (comma-separated, default ``application``)

Exit codes: ``0`` = all executed steps passed; ``1`` = at least one step failed.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

# Repo layout: python/scripts/this_file.py → python/src on path
_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from apollo_client import (  # noqa: E402
    ApolloAdminClient,
    ApolloApiError,
    ApolloClient,
    ApolloOpenAPIClient,
    ApolloRuntimeClient,
    from_env,
)
from apollo_client.config import ApolloClientConfig  # noqa: E402


def _log(title: str, detail: str = "") -> None:
    line = f"[live-verify] {title}"
    if detail:
        line = f"{line} — {detail}"
    print(line, flush=True)


def _fail(msg: str) -> None:
    print(f"[live-verify] FAIL: {msg}", file=sys.stderr, flush=True)


def _merge_ns_list() -> list[str]:
    raw = os.environ.get("APOLLO_VERIFY_MERGE_NAMESPACES", "application").strip()
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    return parts or ["application"]


def _run_config_service(cfg: ApolloClientConfig, verify_ns: str) -> bool:
    ok = True
    _log("1. RuntimeClient.get_namespace_config", verify_ns)
    try:
        with ApolloRuntimeClient(cfg) as rt:
            resp = rt.get_namespace_config(verify_ns)
            keys = list(resp.configurations.keys())[:8]
            _log("   keys (sample)", json.dumps(keys))
    except ApolloApiError as exc:
        _fail(f"runtime read: {exc}")
        ok = False

    _log("2. RuntimeClient.get_merged_config", str(_merge_ns_list()))
    try:
        with ApolloRuntimeClient(cfg) as rt:
            merged = rt.get_merged_config(_merge_ns_list())
            sample = dict(list(merged.items())[:5])
            _log("   merged sample", json.dumps(sample))
    except ApolloApiError as exc:
        _fail(f"merged read: {exc}")
        ok = False

    _log("3. RuntimeClient.get_feature_flags", "namespace feature-flags (optional)")
    try:
        with ApolloRuntimeClient(cfg) as rt:
            flags = rt.get_feature_flags("feature-flags")
            _log("   flags", json.dumps(dict(list(flags.items())[:10])))
    except ApolloApiError as exc:
        if exc.context.get("status_code") == 404:
            _log("   skipped", "no feature-flags namespace (404)")
        else:
            _fail(f"feature flags: {exc}")
            ok = False

    _log("4. ApolloClient (legacy facade) get_config", verify_ns)
    try:
        with ApolloClient(cfg) as client:
            resp = client.get_config(verify_ns)
            _log("   releaseKey", str(resp.releaseKey))
    except ApolloApiError as exc:
        _fail(f"legacy client: {exc}")
        ok = False

    return ok


def _run_openapi_read(cfg: ApolloClientConfig, verify_ns: str) -> bool:
    if not cfg.openapi_base_url:
        _log("5–7. OpenAPI reads", "skipped (APOLLO_OPENAPI_URL unset)")
        return True
    ok = True
    app_id, cluster = cfg.app_id, cfg.cluster

    _log("5. OpenAPI get_app", app_id)
    try:
        with ApolloOpenAPIClient(cfg) as api:
            app = api.get_app(app_id)
            _log("   app payload keys", json.dumps(list(app.keys())[:12]))
    except ApolloApiError as exc:
        _fail(f"get_app: {exc}")
        ok = False

    _log("6. OpenAPI get_namespace", f"{app_id}/{cluster}/{verify_ns}")
    try:
        with ApolloOpenAPIClient(cfg) as api:
            ns = api.get_namespace(app_id, cluster, verify_ns)
            _log("   namespace keys", json.dumps(list(ns.keys())[:12]))
    except ApolloApiError as exc:
        _fail(f"get_namespace: {exc}")
        ok = False

    if not cfg.portal_env:
        _log("7. lock + list_items_paged", "skipped (set APOLLO_PORTAL_ENV for env APIs)")
        return ok

    _log("7a. get_namespace_lock")
    try:
        with ApolloOpenAPIClient(cfg) as api:
            lock = api.get_namespace_lock(app_id, cluster, verify_ns)
            _log("   lock", json.dumps(lock))
    except (ApolloApiError, ValueError) as exc:
        _fail(f"lock: {exc}")
        ok = False

    _log("7b. list_items_paged (first page)")
    try:
        with ApolloOpenAPIClient(cfg) as api:
            page = api.list_items_paged(app_id, cluster, verify_ns, page=0, size=10)
            total = page.get("total")
            content = page.get("content") or []
            _log("   total, first keys", json.dumps({"total": total, "n": len(content)}))
    except (ApolloApiError, ValueError) as exc:
        _fail(f"list_items: {exc}")
        ok = False

    _log("8. AdminClient.dry_run_reconcile (no writes)")
    if not cfg.portal_env:
        return ok
    try:
        with ApolloAdminClient(cfg) as admin:
            plan = admin.dry_run_reconcile(
                app_id,
                cluster,
                verify_ns,
                {"__sdk_probe__": "1"},
            )
            _log(
                "   plan",
                json.dumps(
                    {
                        "would_create": plan.would_create_items[:5],
                        "would_update": plan.would_update_items[:5],
                        "would_delete": plan.would_delete_items[:5],
                        "would_publish": plan.would_publish,
                    }
                ),
            )
    except (ApolloApiError, ValueError) as exc:
        _fail(f"dry_run: {exc}")
        ok = False

    return ok


def _run_write_smoke(cfg: ApolloClientConfig, verify_ns: str) -> bool:
    if not cfg.openapi_base_url or not cfg.portal_env:
        _fail("--write-smoke needs APOLLO_OPENAPI_URL and APOLLO_PORTAL_ENV")
        return False
    ok = True
    app_id, cluster = cfg.app_id, cfg.cluster
    key = os.environ.get("APOLLO_WRITE_SMOKE_KEY", "__apollo_sdk_verify__").strip()
    value = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    _log("9. write-smoke ensure_app", app_id)
    try:
        with ApolloAdminClient(cfg) as admin:
            r = admin.ensure_app(app_id)
            _log("   result", json.dumps({"created": r.created, "unchanged": r.unchanged}))
            if r.errors:
                _fail("; ".join(r.errors))
                ok = False
    except ApolloApiError as exc:
        _fail(f"ensure_app: {exc}")
        ok = False

    _log("10. write-smoke ensure_namespace", verify_ns)
    try:
        with ApolloAdminClient(cfg) as admin:
            r = admin.ensure_namespace(app_id, cluster, verify_ns, "properties")
            _log("   result", json.dumps({"created": r.created, "unchanged": r.unchanged}))
            if r.errors:
                _fail("; ".join(r.errors))
                ok = False
    except ApolloApiError as exc:
        _fail(f"ensure_namespace: {exc}")
        ok = False

    _log("11. write-smoke ensure_namespace_items (publish=False)", key)
    try:
        with ApolloAdminClient(cfg) as admin:
            r = admin.ensure_namespace_items(
                app_id,
                cluster,
                verify_ns,
                {key: value},
                publish=False,
                fail_fast=True,
            )
            _log(
                "   result",
                json.dumps(
                    {
                        "created": r.created,
                        "updated": r.updated,
                        "errors": r.errors,
                        "per_key": [f"{m.key}:{m.status}" for m in r.per_key],
                    }
                ),
            )
            if r.errors:
                ok = False
    except ApolloApiError as exc:
        _fail(f"ensure_namespace_items: {exc}")
        ok = False

    _log("12. write-smoke idempotent re-run")
    try:
        with ApolloAdminClient(cfg) as admin:
            r = admin.ensure_namespace_items(
                app_id,
                cluster,
                verify_ns,
                {key: value},
                publish=False,
                fail_fast=True,
            )
            _log(
                "   result",
                json.dumps(
                    {
                        "created": r.created,
                        "updated": r.updated,
                        "unchanged": r.unchanged,
                        "errors": r.errors,
                    }
                ),
            )
    except ApolloApiError as exc:
        _fail(f"idempotent run: {exc}")
        ok = False

    return ok


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write-smoke",
        action="store_true",
        help="Perform idempotent Portal writes (item in APOLLO_VERIFY_NAMESPACE; no publish).",
    )
    args = parser.parse_args()

    verify_ns = os.environ.get("APOLLO_VERIFY_NAMESPACE", "application").strip() or "application"

    _log("0. build config", "from_env()")
    try:
        cfg = from_env()
    except ValueError as exc:
        _fail(str(exc))
        return 1

    all_ok = True
    all_ok &= _run_config_service(cfg, verify_ns)
    all_ok &= _run_openapi_read(cfg, verify_ns)

    if args.write_smoke:
        all_ok &= _run_write_smoke(cfg, verify_ns)

    if all_ok:
        _log("DONE", "all steps completed")
        return 0
    _log("DONE", "completed with failures — see stderr")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
