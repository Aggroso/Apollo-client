"""Secret redaction."""

from __future__ import annotations

import json

from apollo_client.redaction import redact_sensitive


def test_mapping_redacts_sensitive_keys() -> None:
    data = {"client_secret": "s3cr3t", "ok": "1"}
    out = redact_sensitive(data)
    assert isinstance(out, dict)
    assert out["client_secret"] == "***"
    assert out["ok"] == "1"


def test_nested_mapping() -> None:
    data = {"outer": {"api_key": "x", "y": 2}}
    out = redact_sensitive(data)
    assert out["outer"]["api_key"] == "***"
    assert out["outer"]["y"] == 2


def test_list_with_dict_entries() -> None:
    data = {"items": [{"password": "p"}, "plain"]}
    out = redact_sensitive(data)
    assert out["items"][0]["password"] == "***"
    assert out["items"][1] == "plain"


def test_json_string_dict() -> None:
    payload = json.dumps({"Authorization": "Bearer xyz", "a": 1})
    out = redact_sensitive(payload)
    assert isinstance(out, str)
    parsed = json.loads(out)
    assert parsed["Authorization"] == "***"
    assert parsed["a"] == 1


def test_json_string_invalid_falls_back_plain() -> None:
    out = redact_sensitive("{ not json bearer secret ")
    assert isinstance(out, str)


def test_json_array_string_plain_redact() -> None:
    out = redact_sensitive('["Bearer abc"]')
    assert isinstance(out, str)


def test_plain_text_bearer() -> None:
    out = redact_sensitive("Authorization: Bearer abc.def.ghi")
    assert "abc.def" not in out
    assert "***" in out


def test_non_str_mapping_coerced() -> None:
    out = redact_sensitive(123)  # type: ignore[arg-type]
    assert out == "123"
