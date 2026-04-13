"""Pydantic models for Config Service JSON (values are strings)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ConfigServiceResponse(BaseModel):
    """Response from ``GET /configs/{appId}/{cluster}/{namespace}``."""

    model_config = ConfigDict(extra="ignore")

    appId: str
    cluster: str
    namespaceName: str
    configurations: dict[str, str] = Field(default_factory=dict)
    releaseKey: str | None = None

    @field_validator("configurations", mode="before")
    @classmethod
    def _normalize_configurations(cls, value: object) -> dict[str, str]:
        if value is None:
            return {}
        if not isinstance(value, dict):
            msg = "configurations must be a mapping or null"
            raise TypeError(msg)
        out: dict[str, str] = {}
        for key, raw in value.items():
            out[str(key)] = raw if isinstance(raw, str) else str(raw)
        return out


class OpenAPIObject(BaseModel):
    """Generic OpenAPI resource payload."""

    model_config = ConfigDict(extra="allow")
