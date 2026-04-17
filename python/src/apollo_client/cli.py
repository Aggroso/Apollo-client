"""Minimal ``apollo-admin`` CLI wrapping OpenAPI / admin flows."""

from __future__ import annotations

import argparse
import json
import os
import sys

from apollo_client.admin.client import ApolloAdminClient
from apollo_client.config import ApolloClientConfig
from apollo_client.config_env import from_env, from_env_openapi_required
from apollo_client.openapi.client import ApolloOpenAPIClient


def _load_config(*, require_openapi: bool) -> ApolloClientConfig:
    if require_openapi:
        return from_env_openapi_required()
    return from_env()


def run() -> None:
    """Console script entry (``sys.exit`` with status)."""
    raise SystemExit(main())


def main(argv: list[str] | None = None) -> int:
    """Entry point for ``apollo-admin`` console script."""
    argv = argv if argv is not None else sys.argv[1:]
    parser = argparse.ArgumentParser(prog="apollo-admin")
    sub = parser.add_subparsers(dest="command", required=True)

    p_app = sub.add_parser("ensure-app", help="Create app if missing (OpenAPI)")
    p_app.add_argument("app_id")
    p_app.add_argument("--name", default=None)

    p_ns = sub.add_parser("ensure-namespace", help="Create namespace if missing (OpenAPI)")
    p_ns.add_argument("app_id")
    p_ns.add_argument("cluster")
    p_ns.add_argument("namespace")
    p_ns.add_argument("--format", default="properties", dest="namespace_format")

    p_sync = sub.add_parser(
        "sync-items",
        help="Reconcile key=value JSON map (admin; requires portal_env)",
    )
    p_sync.add_argument("app_id")
    p_sync.add_argument("cluster")
    p_sync.add_argument("namespace")
    p_sync.add_argument("json_file", help="Path to JSON object of key -> value strings")
    p_sync.add_argument("--dry-run", action="store_true")
    p_sync.add_argument("--no-publish", action="store_true")

    p_pub = sub.add_parser("publish", help="Publish namespace release")
    p_pub.add_argument("app_id")
    p_pub.add_argument("cluster")
    p_pub.add_argument("namespace")
    p_pub.add_argument("release_title")
    p_pub.add_argument("--comment", default="")
    p_pub.add_argument("--released-by", default=None)

    p_rb = sub.add_parser("rollback", help="Rollback release by id (env OpenAPI)")
    p_rb.add_argument("release_id")
    p_rb.add_argument("--operator", default=os.getenv("APOLLO_OPERATOR", "apollo-config-client"))

    args = parser.parse_args(argv)

    if args.command == "ensure-app":
        cfg = _load_config(require_openapi=True)
        with ApolloAdminClient(cfg) as admin:
            r = admin.ensure_app(args.app_id, args.name)
        print(json.dumps({"created": r.created, "unchanged": r.unchanged, "errors": r.errors}))
        return 0 if not r.errors else 2

    if args.command == "ensure-namespace":
        cfg = _load_config(require_openapi=True)
        with ApolloAdminClient(cfg) as admin:
            r = admin.ensure_namespace(
                args.app_id, args.cluster, args.namespace, args.namespace_format
            )
        print(json.dumps({"created": r.created, "unchanged": r.unchanged, "errors": r.errors}))
        return 0 if not r.errors else 2

    if args.command == "sync-items":
        cfg = _load_config(require_openapi=True)
        with open(args.json_file, encoding="utf-8") as f:
            desired = json.load(f)
        if not isinstance(desired, dict):
            print("json_file must contain a JSON object", file=sys.stderr)
            return 2
        desired_s = {str(k): str(v) for k, v in desired.items()}
        with ApolloAdminClient(cfg) as admin:
            if args.dry_run:
                plan = admin.dry_run_reconcile(
                    args.app_id, args.cluster, args.namespace, desired_s
                )
                print(
                    json.dumps(
                        {
                            "would_create": plan.would_create_items,
                            "would_update": plan.would_update_items,
                            "would_delete": plan.would_delete_items,
                            "would_publish": plan.would_publish,
                        }
                    )
                )
                return 0
            r = admin.ensure_namespace_items(
                args.app_id,
                args.cluster,
                args.namespace,
                desired_s,
                publish=not args.no_publish,
            )
        print(
            json.dumps(
                {
                    "created": r.created,
                    "updated": r.updated,
                    "unchanged": r.unchanged,
                    "published_release_id": r.published_release_id,
                    "errors": r.errors,
                }
            )
        )
        return 0 if not r.errors else 2

    if args.command == "publish":
        cfg = _load_config(require_openapi=True)
        with ApolloOpenAPIClient(cfg) as api:
            api.release_namespace(
                args.app_id,
                args.cluster,
                args.namespace,
                args.release_title,
                args.comment,
                released_by=args.released_by,
            )
        print("{}")
        return 0

    if args.command == "rollback":
        cfg = _load_config(require_openapi=True)
        with ApolloOpenAPIClient(cfg) as api:
            api.rollback_release(args.release_id, args.operator)
        print("{}")
        return 0

    return 2  # pragma: no cover — argparse subparsers exhaust commands
