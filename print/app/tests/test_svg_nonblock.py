"""SVG rasterization must not block other requests (WRE-925)."""
import base64, io, threading, time
from contextlib import contextmanager
from escpos.printer import Dummy
from fastapi.testclient import TestClient
from PIL import Image
from app import main as main_mod
from app.tests.test_concurrency import configured_options  # noqa: F401  (fixture)

def test_svg_render_does_not_block_other_requests(configured_options, monkeypatch, tmp_path):
    monkeypatch.setattr(main_mod.templates_store, "TEMPLATES_DIR", str(tmp_path))
    def slow_render(svg_bytes, *, width_px=576, timeout=15.0):
        time.sleep(1)
        buf = io.BytesIO()
        Image.new("L", (width_px, 10), 255).save(buf, format="PNG")
        return buf.getvalue()
    monkeypatch.setattr(main_mod.svg_mod, "render_svg_to_png", slow_render)
    @contextmanager
    def fake(_o):
        yield Dummy()
    monkeypatch.setattr(main_mod, "thermal_printer", fake)
    with TestClient(main_mod.app) as client:
        svg_resp = {}
        t = threading.Thread(target=lambda: svg_resp.setdefault("r", client.post("/api/print/svg", json={"svg_b64": base64.b64encode(b"<svg/>").decode()})))
        t.start(); time.sleep(0.1)
        started = time.monotonic(); r = client.get("/api/templates"); elapsed = time.monotonic() - started
        t.join()
    assert svg_resp["r"].status_code == 200, svg_resp["r"].text
    assert r.status_code == 200
    assert elapsed < 0.3, f"/api/templates waited {elapsed:.2f}s for the SVG render"
