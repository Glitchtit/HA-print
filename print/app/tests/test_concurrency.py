"""The print routes must not block the event loop, and prints run one at a time.

Every print route talks to the printer over a socket from inside an `async def`
handler. If that happens on the event loop, one print freezes every other
request until it finishes — so these tests check both halves: a print running
must not hold up unrelated requests, and two concurrent prints must not
interleave their bytes on the printer.
"""
from __future__ import annotations

import threading
import time
from contextlib import contextmanager

import pytest
from escpos.printer import Dummy
from fastapi.testclient import TestClient

from app import main as main_mod
from app.options import Options

SHOPPING_BODY = {
    "aisles": [
        {
            "label": "Maitotuotteet",
            "items": [{"name": "Maito", "amount": 1, "unit": "l"}],
        }
    ],
    "done_filter": "strike",
}


@pytest.fixture
def configured_options(monkeypatch):
    """Replace OPTIONS with a configured-looking one so endpoints don't 503."""
    opts = Options(
        printer_host="127.0.0.1",
        printer_port=9100,
        printer_profile="default",
        codepage="CP858",
        image_impl="bitImageRaster",
        enable_cut=False,
        column_width=32,
        debug=False,
        title_style="a1x2-bold",
        header_style="a-bold-underline",
        item_style="b",
        note_style="b",
        beep_after_print=False,
        beep_count=2,
        beep_duration_ms=200,
        print_density=5,
        header_text="",
        footer_text="",
    )
    monkeypatch.setattr(main_mod, "OPTIONS", opts)
    yield opts


@pytest.fixture
def slow_printer(monkeypatch):
    """Replace thermal_printer with one that takes 1 s and counts overlaps."""
    counter = {"current": 0, "max": 0}
    lock = threading.Lock()

    @contextmanager
    def _fake(_options):
        with lock:
            counter["current"] += 1
            counter["max"] = max(counter["max"], counter["current"])
        try:
            time.sleep(1)
            yield Dummy()
        finally:
            with lock:
                counter["current"] -= 1

    monkeypatch.setattr(main_mod, "thermal_printer", _fake)
    yield counter


def test_print_does_not_block_other_requests(configured_options, slow_printer, monkeypatch, tmp_path):
    # The other request lists templates; keep it off the real /data, which CI lacks.
    monkeypatch.setattr(main_mod.templates_store, "TEMPLATES_DIR", str(tmp_path))
    with TestClient(main_mod.app) as client:
        status: dict[str, int] = {}

        def _print():
            status["print"] = client.post(
                "/api/print/shopping-list", json=SHOPPING_BODY
            ).status_code

        t = threading.Thread(target=_print)
        t.start()
        time.sleep(0.1)  # let the print start and block, if it blocks at all

        started = time.monotonic()
        other = client.get("/api/templates")
        elapsed = time.monotonic() - started

        t.join()

    assert other.status_code == 200
    assert elapsed < 0.3, f"/api/templates waited {elapsed:.2f}s for the print"
    assert status.get("print") == 200


def test_prints_run_one_at_a_time(configured_options, slow_printer):
    with TestClient(main_mod.app) as client:
        status: dict[str, int] = {}

        def _print(key):
            status[key] = client.post(
                "/api/print/shopping-list", json=SHOPPING_BODY
            ).status_code

        t1 = threading.Thread(target=_print, args=("a",))
        t2 = threading.Thread(target=_print, args=("b",))
        t1.start()
        t2.start()
        t1.join()
        t2.join()

    assert slow_printer["max"] == 1
    assert status.get("a") == 200
    assert status.get("b") == 200