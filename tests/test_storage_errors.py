"""Storage's own refusal reason reaches the person, not httpx's status line.

Loads clients/storage.py without the `homeassistant` package: homeassistant.util.ssl
is stubbed and the clients directory is made into a synthetic package so that
`from .errors import raise_for_error` resolves.
"""
from __future__ import annotations

import asyncio
import importlib
import sys
import types
from pathlib import Path

import httpx
import pytest

PKG_NAME = "ha_print_clients_under_test"
_CLIENTS_DIR = (
    Path(__file__).resolve().parents[1] / "custom_components" / "ha_print" / "clients"
)


def _load_storage():
    names = ["homeassistant", "homeassistant.util", "homeassistant.util.ssl", PKG_NAME]
    saved = {name: sys.modules.get(name) for name in names}
    try:
        for name in names[:3]:
            sys.modules[name] = types.ModuleType(name)
        sys.modules["homeassistant.util.ssl"].get_default_context = lambda: None
        pkg = types.ModuleType(PKG_NAME)
        pkg.__path__ = [str(_CLIENTS_DIR)]
        sys.modules[PKG_NAME] = pkg
        return importlib.import_module(f"{PKG_NAME}.storage")
    finally:
        for name, mod in saved.items():
            if mod is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = mod


storage_mod = _load_storage()


def _mock_answer(monkeypatch, handler):
    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        storage_mod.httpx,
        "AsyncClient",
        lambda **kw: real_client(
            transport=httpx.MockTransport(handler),
            **{k: v for k, v in kw.items() if k != "verify"},
        ),
    )


def test_a_storage_refusal_shows_storage_reason(monkeypatch):
    def handler(request):
        return httpx.Response(503, json={"detail": "Storage database is locked, try again"})

    _mock_answer(monkeypatch, handler)
    client = storage_mod.StorageClient("http://local-storage:8099")

    with pytest.raises(RuntimeError) as excinfo:
        asyncio.run(client.fetch_shopping_list())

    assert str(excinfo.value) == "Storage database is locked, try again"
    assert "mozilla" not in str(excinfo.value)


def test_an_nginx_502_page_shows_the_status_not_html(monkeypatch):
    def handler(request):
        return httpx.Response(
            502,
            headers={"content-type": "text/html"},
            text="<html>\r\n<head><title>502 Bad Gateway</title></head>\r\n"
            "<body>\r\n<center><h1>502 Bad Gateway</h1></center>\r\n"
            "<hr><center>nginx</center>\r\n</body>\r\n</html>\r\n",
        )

    _mock_answer(monkeypatch, handler)
    client = storage_mod.StorageClient("http://local-storage:8099")

    with pytest.raises(RuntimeError) as excinfo:
        asyncio.run(client.fetch_shopping_list())

    message = str(excinfo.value)
    assert "502" in message
    assert "<html" not in message.lower()


def test_a_missing_recipe_image_is_still_none(monkeypatch):
    def handler(request):
        return httpx.Response(404, json={"detail": "No such file"})

    _mock_answer(monkeypatch, handler)
    client = storage_mod.StorageClient("http://local-storage:8099")

    assert asyncio.run(client.fetch_recipe_image("nope.png")) is None