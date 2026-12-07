"""A refused print tells the person why, not what httpx's status line says."""

import importlib.util
from pathlib import Path

import httpx
import pytest

_spec = importlib.util.spec_from_file_location(
    "errors_under_test",
    Path(__file__).resolve().parents[1]
    / "custom_components"
    / "ha_print"
    / "clients"
    / "errors.py",
)
errors_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(errors_mod)


def _response(status: int, **kwargs) -> httpx.Response:
    return httpx.Response(
        status, request=httpx.Request("POST", "http://ha-print:8100/api/print/recipe"), **kwargs
    )


def test_the_addons_detail_reaches_the_message_instead_of_the_mozilla_link():
    r = _response(
        503, json={"detail": "Printer not reachable at 1.2.3.4:9100: Connection refused"}
    )

    with pytest.raises(RuntimeError) as excinfo:
        errors_mod.raise_for_error(r)

    assert "Printer not reachable" in str(excinfo.value)
    assert "developer.mozilla.org" not in str(excinfo.value)


def test_a_plain_text_body_is_passed_through():
    r = _response(500, text="boom")

    with pytest.raises(RuntimeError) as excinfo:
        errors_mod.raise_for_error(r)

    assert str(excinfo.value) == "boom"


def test_an_empty_body_falls_back_to_the_status_line():
    r = _response(502, content=b"")

    with pytest.raises(RuntimeError) as excinfo:
        errors_mod.raise_for_error(r)

    assert "502" in str(excinfo.value)


def test_a_successful_response_raises_nothing():
    errors_mod.raise_for_error(_response(200, json={"ok": True}))