"""Exception types."""

from __future__ import annotations

from apollo_client.errors import ApolloApiError, ApolloClientError


def test_client_error_str_without_details() -> None:
    exc = ApolloClientError("oops", context={"k": 1})
    assert str(exc) == "oops"


def test_client_error_str_with_details() -> None:
    exc = ApolloApiError("bad", context={"status_code": 404}, details="body")
    assert "bad" in str(exc)
    assert "details=body" in str(exc)


def test_subclass_context() -> None:
    exc = ApolloApiError("x", context={"retryable": False})
    assert exc.context["retryable"] is False
