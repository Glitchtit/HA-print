"""An empty shopping list is refused instead of printing an "(empty list)" slip (WRE-1068).

Loads the integration's __init__.py against stubbed homeassistant/voluptuous
modules, runs async_setup_entry with stub Storage and Printer clients, and calls
the registered shopping_list service.
"""
from __future__ import annotations

import asyncio
import importlib.util
import pathlib
import sys
import types

import pytest

_PKG = "ha_print_svc"
_DIR = pathlib.Path(__file__).resolve().parents[1] / "custom_components" / "ha_print"


class HomeAssistantError(Exception):
    pass


_STUBS = {
    "homeassistant": {},
    "homeassistant.util": {},
    "homeassistant.util.ssl": {"get_default_context": lambda: None},
    "homeassistant.components": {},
    "homeassistant.components.hassio": {"get_supervisor_client": lambda hass: None},
    "homeassistant.config_entries": {"ConfigEntry": object},
    "homeassistant.core": {
        "HomeAssistant": object,
        "ServiceCall": object,
        "SupportsResponse": types.SimpleNamespace(OPTIONAL="optional"),
    },
    "homeassistant.exceptions": {"HomeAssistantError": HomeAssistantError},
    "homeassistant.helpers": {},
    "homeassistant.helpers.hassio": {"is_hassio": lambda hass: False},
    "homeassistant.helpers.service": {"async_get_all_descriptions": None},
    "voluptuous": {
        "Schema": lambda *a, **k: None,
        "Optional": lambda *a, **k: a[0],
        "Required": lambda *a, **k: a[0],
        "In": lambda *a, **k: None,
        "Coerce": lambda *a, **k: None,
    },
}


def _load_integration():
    """Load the integration package against stubs, then put sys.modules back."""
    names = [*_STUBS, _PKG]
    saved = {name: sys.modules.get(name) for name in names}
    loaded = []
    try:
        for name, attrs in _STUBS.items():
            mod = types.ModuleType(name)
            for key, value in attrs.items():
                setattr(mod, key, value)
            sys.modules[name] = mod
        spec = importlib.util.spec_from_file_location(
            _PKG, _DIR / "__init__.py", submodule_search_locations=[str(_DIR)]
        )
        mod = importlib.util.module_from_spec(spec)
        sys.modules[_PKG] = mod
        spec.loader.exec_module(mod)
        loaded = [n for n in sys.modules if n.startswith(f"{_PKG}.")]
        return mod
    finally:
        for name in loaded:
            sys.modules.pop(name, None)
        for name, mod in saved.items():
            if mod is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = mod


integration = _load_integration()


class _Storage:
    def __init__(self, items):
        self._items = items

    async def fetch_shopping_list(self):
        return self._items

    async def fetch_products(self):
        return [{"id": 1, "name": "Maito", "product_group_id": 1}]

    async def fetch_product_groups(self):
        return [{"id": 1, "name": "Maitotuotteet"}]


class _Printer:
    def __init__(self, url):
        self.jobs = []

    async def print_shopping_list(self, payload):
        self.jobs.append(payload)


class _Services:
    def __init__(self):
        self.handlers = {}

    def has_service(self, domain, name):
        return False

    def async_register(self, domain, name, handler, **kwargs):
        self.handlers[name] = handler


def _service(monkeypatch, items):
    """The registered shopping_list handler and the stub printer it posts to."""
    printers = []

    def make_printer(url):
        printers.append(_Printer(url))
        return printers[-1]

    async def discover(hass, slug_patterns, port):
        return "http://storage:8099" if port == 8099 else None

    async def no_descriptions(hass):
        return None

    monkeypatch.setattr(integration, "PrinterClient", make_printer)
    monkeypatch.setattr(integration, "StorageClient", lambda url: _Storage(items))
    monkeypatch.setattr(integration, "discover_addon_url", discover)
    monkeypatch.setattr(integration, "async_get_all_descriptions", no_descriptions)

    hass = types.SimpleNamespace(data={integration.DOMAIN: {}}, services=_Services())
    entry = types.SimpleNamespace(entry_id="e1", data={integration.CONF_ADDON_URL: "http://print:8099"})
    assert asyncio.run(integration.async_setup_entry(hass, entry))
    return hass.services.handlers[integration.SERVICE_SHOPPING_LIST], printers[0]


def _call(done_filter):
    return types.SimpleNamespace(data={"done_filter": done_filter})


def test_an_empty_list_is_refused_and_nothing_prints(monkeypatch):
    handler, printer = _service(monkeypatch, [])

    with pytest.raises(HomeAssistantError, match="Shopping list is empty; nothing printed"):
        asyncio.run(handler(_call("strike")))

    assert printer.jobs == []


def test_all_done_with_skip_is_refused_and_nothing_prints(monkeypatch):
    handler, printer = _service(monkeypatch, [{"product_id": 1, "amount": 1, "done": 1}])

    with pytest.raises(HomeAssistantError, match="Every item on the shopping list is done"):
        asyncio.run(handler(_call("skip")))

    assert printer.jobs == []


@pytest.mark.parametrize("done_filter", ["strike", "include"])
def test_all_done_without_skip_still_prints(monkeypatch, done_filter):
    handler, printer = _service(monkeypatch, [{"product_id": 1, "amount": 1, "done": 1}])

    asyncio.run(handler(_call(done_filter)))

    assert len(printer.jobs) == 1
    assert printer.jobs[0]["done_filter"] == done_filter


def test_one_open_item_with_skip_prints(monkeypatch):
    items = [
        {"product_id": 1, "amount": 1, "done": 1},
        {"product_id": 1, "amount": 2, "done": 0},
    ]
    handler, printer = _service(monkeypatch, items)

    asyncio.run(handler(_call("skip")))

    assert len(printer.jobs) == 1
    assert [it["done"] for it in printer.jobs[0]["aisles"][0]["items"]] == [False, True]
