"""Pydantic models."""

from __future__ import annotations

import pytest

from apollo_client.models import ConfigServiceResponse


def test_valid_response() -> None:
    m = ConfigServiceResponse.model_validate(
        {
            "appId": "x",
            "cluster": "c",
            "namespaceName": "n",
            "configurations": {"K": "v"},
            "releaseKey": "r1",
        }
    )
    assert m.configurations == {"K": "v"}
    assert m.releaseKey == "r1"


def test_configurations_null_becomes_empty() -> None:
    m = ConfigServiceResponse.model_validate(
        {
            "appId": "x",
            "cluster": "c",
            "namespaceName": "n",
            "configurations": None,
        }
    )
    assert m.configurations == {}


def test_configurations_coerce_values() -> None:
    m = ConfigServiceResponse.model_validate(
        {
            "appId": "x",
            "cluster": "c",
            "namespaceName": "n",
            "configurations": {"N": 42},
        }
    )
    assert m.configurations == {"N": "42"}


def test_extra_top_level_ignored() -> None:
    m = ConfigServiceResponse.model_validate(
        {
            "appId": "x",
            "cluster": "c",
            "namespaceName": "n",
            "foo": "bar",
        }
    )
    assert m.configurations == {}


def test_configurations_wrong_type() -> None:
    with pytest.raises(TypeError, match="mapping"):
        ConfigServiceResponse.model_validate(
            {
                "appId": "x",
                "cluster": "c",
                "namespaceName": "n",
                "configurations": [],
            }
        )
