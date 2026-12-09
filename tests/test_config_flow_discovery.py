"""Setup form: finds the add-on under its store-prefixed slug (WRE-558)."""
from __future__ import annotations

import asyncio
import importlib.util
import pathlib
import sys
import types

_PKG = "ha_print_cf"
_DIR = pathlib.Path(__file__).resolve().parents[1] / "custom_components" / "ha_print"


class _Addons:
    """Supervisor with the add-on installed from the HA-apps store."""

    async def list(self):
        return [
            types.SimpleNamespace(slug="0a9ed235_ha_storage", name="Storage"),
            types.SimpleNamespace(slug="0a9ed235_ha_print", name="Print"),
        ]

    async def addon_info(self, slug):
        assert slug == "0a9ed235_ha_print"
        return types.SimpleNamespace(hostname="0a9ed235-ha-print", ip_address=None)


_SUPERVISOR = types.SimpleNamespace(addons=_Addons())


class _ConfigFlow:
    def __init_subclass__(cls, **kwargs):
        pass


_STUBS = {
    "homeassistant": {},
    "homeassistant.util": {},
    "homeassistant.util.ssl": {"get_default_context": lambda: None},
    "homeassistant.components": {},
    "homeassistant.components.hassio": {"get_supervisor_client": lambda hass: _SUPERVISOR},
    "homeassistant.core": {"HomeAssistant": object},
    "homeassistant.helpers": {},
    "homeassistant.helpers.hassio": {"is_hassio": lambda hass: True},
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


def test_form_discovers_prefixed_slug():
    assert asyncio.run(config_flow._discover_addon_url(object())) == "http://0a9ed235-ha-print:8099"


def test_default_url_is_store_hostname():
    assert config_flow.DEFAULT_ADDON_URL == "http://0a9ed235-ha-print:8099"
