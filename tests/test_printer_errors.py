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


def _load_printer():
    """Load clients/printer.py against a stub of homeassistant.util.ssl, then restore sys.modules."""
    import sys
    import types

    pkg_name = "ha_print_clients_under_test"
    clients_dir = Path(__file__).resolve().parents[1] / "custom_components" / "ha_print" / "clients"
    names = ["homeassistant", "homeassistant.util", "homeassistant.util.ssl", pkg_name,
             f"{pkg_name}.errors", f"{pkg_name}.printer"]
    saved = {name: sys.modules.get(name) for name in names}
    try:
        for name in names[:3]:
            sys.modules[name] = types.ModuleType(name)
        sys.modules["homeassistant.util.ssl"].get_default_context = lambda: None
        pkg = types.ModuleType(pkg_name)
        pkg.__path__ = [str(clients_dir)]
        sys.modules[pkg_name] = pkg
        for name in ("errors", "printer"):
            spec = importlib.util.spec_from_file_location(f"{pkg_name}.{name}", clients_dir / f"{name}.py")
            mod = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = mod
            spec.loader.exec_module(mod)
        return mod
    finally:
        for name, mod in saved.items():
            if mod is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = mod


printer_mod = _load_printer()


@pytest.mark.parametrize("method", ["print_recipe", "print_shopping_list"])
def test_a_timeout_says_the_addon_did_not_answer(monkeypatch, method):
    import asyncio

    def _time_out(request):
        raise httpx.ReadTimeout("", request=request)

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        printer_mod.httpx,
        "AsyncClient",
        lambda **kw: real_client(transport=httpx.MockTransport(_time_out), **kw),
    )
    client = printer_mod.PrinterClient("http://ha-print:8099")

    with pytest.raises(RuntimeError) as excinfo:
        asyncio.run(getattr(client, method)({}))

    assert "did not answer within 20 s" in str(excinfo.value)
