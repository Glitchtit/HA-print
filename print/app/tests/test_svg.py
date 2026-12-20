"""Tests for server-side SVG rasterization and its security blocklist."""
from __future__ import annotations

import subprocess

import pytest

from app import svg as svg_mod
from app.svg import SvgError, render_svg_to_png, rsvg_available

VALID = (
    b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10">'
    b'<rect width="10" height="10"/></svg>'
)


def test_rejects_empty():
    with pytest.raises(SvgError):
        render_svg_to_png(b"")


def test_rejects_script():
    with pytest.raises(SvgError):
        render_svg_to_png(b"<svg><script>alert(1)</script></svg>")


def test_rejects_doctype_entity():
    with pytest.raises(SvgError):
        render_svg_to_png(b'<!DOCTYPE svg [<!ENTITY x "y">]><svg/>')


def test_rejects_entity_without_doctype():
    with pytest.raises(SvgError):
        render_svg_to_png(b'<!ENTITY x "y"><svg/>')


def test_rejects_doctype_with_internal_subset():
    with pytest.raises(SvgError):
        render_svg_to_png(
            b'<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" "svg11.dtd" '
            b'[<!ATTLIST svg x CDATA "1">]><svg/>'
        )


def test_rejects_doctype_with_internal_subset_after_gt_in_literal():
    # A '>' inside the quoted literal must not end the DOCTYPE early.
    with pytest.raises(SvgError):
        render_svg_to_png(b'<!DOCTYPE svg SYSTEM "a>b" [<!ATTLIST svg x CDATA "1">]><svg/>')


PLAIN_DOCTYPE_SVG = (
    b'<?xml version="1.0" encoding="UTF-8"?>\n'
    b'<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" '
    b'"http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd">\n' + VALID
)


@pytest.mark.parametrize("svg", [
    PLAIN_DOCTYPE_SVG,
    b"<!DOCTYPE svg>" + VALID,
    b"<!doctype svg SYSTEM 'file:///etc/passwd'>" + VALID,
])
def test_plain_doctype_is_accepted_and_not_passed_to_renderer(svg, monkeypatch):
    seen = {}

    def fake_run(cmd, *, input, **kwargs):
        seen["input"] = input
        return subprocess.CompletedProcess(cmd, 0, stdout=b"png", stderr=b"")

    monkeypatch.setattr(svg_mod.subprocess, "run", fake_run)
    assert render_svg_to_png(svg) == b"png"
    assert b"DOCTYPE" not in seen["input"].upper()
    assert VALID in seen["input"]


@pytest.mark.skipif(not rsvg_available(), reason="rsvg-convert not installed")
def test_plain_doctype_svg_renders_png():
    png = render_svg_to_png(PLAIN_DOCTYPE_SVG, width_px=64)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"


ENTITY_SVG = (
    '<?xml version="1.0" encoding="{enc}"?>'
    '<!DOCTYPE svg [<!ENTITY c "black">]>'
    '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10">'
    '<rect width="10" height="10" fill="&c;"/></svg>'
)


@pytest.mark.parametrize("data", [
    ENTITY_SVG.format(enc="UTF-16").encode("utf-16"),
    ENTITY_SVG.format(enc="UTF-16").encode("utf-16-le"),
    ENTITY_SVG.format(enc="IBM037").encode("cp037"),
    ENTITY_SVG.format(enc="UTF-7").encode("utf-7"),
], ids=["utf-16", "utf-16le-no-bom", "cp037", "utf-7"])
def test_rejects_entity_svg_in_other_encodings(data):
    with pytest.raises(SvgError, match="UTF-8"):
        render_svg_to_png(data)


def test_rejects_declared_non_utf8_encoding():
    with pytest.raises(SvgError, match="UTF-8"):
        render_svg_to_png(b'<?xml version="1.0" encoding="ISO-8859-1"?>' + VALID)


@pytest.mark.parametrize("svg", [
    b'<?xml version="1.0" encoding="UTF-8"?>' + VALID,
    b"\xef\xbb\xbf" + VALID,
    VALID.replace(b"<svg", "<!-- Ä -->".encode("utf-8") + b"<svg", 1),
], ids=["declared-utf-8", "utf-8-bom", "utf-8-non-ascii"])
def test_utf8_svg_reaches_renderer(svg, monkeypatch):
    monkeypatch.setattr(
        svg_mod.subprocess, "run",
        lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, stdout=b"png", stderr=b""),
    )
    assert render_svg_to_png(svg) == b"png"


def test_rejects_remote_reference():
    with pytest.raises(SvgError):
        render_svg_to_png(b'<svg><image href="http://evil.example/x.png"/></svg>')


def test_rejects_oversize():
    with pytest.raises(SvgError):
        render_svg_to_png(b"<svg/>" + b" " * (5 * 1024 * 1024))


@pytest.mark.skipif(not rsvg_available(), reason="rsvg-convert not installed")
def test_valid_svg_renders_png():
    png = render_svg_to_png(VALID, width_px=576)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
