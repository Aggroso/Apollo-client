"""Structured outcomes for admin / ensure operations."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal


@dataclass(slots=True)
class KeyMutation:
    """Per-key outcome for bulk item sync."""

    key: str
    status: Literal["created", "updated", "unchanged", "skipped", "failed"]
    detail: str | None = None


@dataclass(slots=True)
class MutationResult:
    """Aggregate result for ensure / publish flows (playbook-aligned fields)."""

    created: bool = False
    updated: bool = False
    unchanged: bool = False
    published_release_id: str | None = None
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    per_key: list[KeyMutation] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ReconcilePlan:
    """Dry-run plan: would_* flags without performing writes."""

    would_create_namespace: bool = False
    would_create_items: list[str] = field(default_factory=list)
    would_update_items: list[str] = field(default_factory=list)
    would_delete_items: list[str] = field(default_factory=list)
    would_publish: bool = False
    notes: list[str] = field(default_factory=list)
