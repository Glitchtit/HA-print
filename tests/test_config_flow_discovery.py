"""Setup form: finds the add-on under its store-prefixed slug (WRE-558)."""
from __future__ import annotations

import asyncio
import importlib.util
import pathlib
import sys
import types

import httpx

_PKG = "ha_print_cf"
_DIR = pathlib.Path(__file__).resolve().parents[1] / "custom_components" / "ha_print"


class _ConfigFlow:
    def __init_subclass__(cls, **kwargs):
        pass


_STUBS = {
    "homeassistant": {},
    "homeassistant.util": {},
    "homeassistant.util.ssl": {"get_default_context": lambda: None},
    "homeassistant.config_entries": {"ConfigFlow": _ConfigFlow},
    "homeassistant.data_entry_flow": {"FlowResult": dict},
    "voluptuous": {"Schema": lambda *a, **k: None, "Required": lambda *a, **k: None},
}


def _load_config_flow():
    """Load const + config_flow against stubs, then put sys.modules back."""
    saved = {name: sys.modules.get(name) for name in [*_STUBS, _PKG, f"{_PKG}.const", f"{_PKG}.config_flow"]}
    try:
        for name, attrs in _STUBS.items():
            mod = types.ModuleType(name)
            for key, value in attrs.items():
                setattr(mod, key, value)
            sys.modules[name] = mod
        pkg = types.ModuleType(_PKG)
        pkg.__path__ = [str(_DIR)]
        sys.modules[_PKG] = pkg
        for name in ("const", "config_flow"):
            spec = importlib.util.spec_from_file_location(f"{_PKG}.{name}", _DIR / f"{name}.py")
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


config_flow = _load_config_flow()


class _Supervisor:
    """Supervisor with the add-on installed from the HA-apps store."""

    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def get(self, url, headers=None):
        request = httpx.Request("GET", url)
        if url == "http://supervisor/addons":
            return httpx.Response(200, request=request, json={"data": {"addons": [
                {"slug": "0a9ed235_ha_storage", "name": "Storage"},
                {"slug": "0a9ed235_ha_print", "name": "Print"},
            ]}})
        if url == "http://supervisor/addons/0a9ed235_ha_print/info":
            return httpx.Response(200, request=request, json={"data": {"hostname": "0a9ed235-ha-print"}})
        return httpx.Response(404, request=request)


def test_form_discovers_prefixed_slug(monkeypatch):
    monkeypatch.setenv("SUPERVISOR_TOKEN", "t")
    monkeypatch.setattr(config_flow.httpx, "AsyncClient", _Supervisor)
    assert asyncio.run(config_flow._discover_addon_url()) == "http://0a9ed235-ha-print:8099"


def test_default_url_is_store_hostname():
    assert config_flow.DEFAULT_ADDON_URL == "http://0a9ed235-ha-print:8099"
