"""Rasterize an uploaded SVG to a fixed-width PNG via ``rsvg-convert`` (librsvg).

librsvg is chosen over cairosvg because it ships as a single Alpine package
(``librsvg`` — no cairo/pango/gdk-pixbuf build chain), renders SVG more
completely, and rasterizes directly at the target width so Pillow only has to
reduce to 1-bit.

Security: librsvg does not execute scripts, but ``<image href="file://...">``
/ remote references and DTD entities are real SSRF / XXE / local-file-disclosure
/ billion-laughs risks. We add a cheap byte-level blocklist on top of librsvg's
own sandboxing, cap the input size, and bound the subprocess wall-clock.
"""
from __future__ import annotations

import logging
import re
import shutil
import subprocess

logger = logging.getLogger(__name__)


class SvgError(RuntimeError):
    """Raised when an SVG is rejected or cannot be rasterized."""


MAX_SVG_BYTES = 4 * 1024 * 1024

# Reject scripts, DTD entities (XXE / billion-laughs), local-file refs, and
# remote http(s) references before handing anything to the renderer.
_BLOCK = re.compile(
    rb"<script|<!ENTITY|<!DOCTYPE|\bfile:|href\s*=\s*['\"]\s*https?:",
    re.IGNORECASE,
)

# A DOCTYPE that only names the SVG DTD (as files from Wikimedia or older
# Illustrator have) is harmless: librsvg never loads an external DTD, and
# without an internal subset ``[...]`` nothing can be declared. Such a line is
# removed before the check and before rendering. One with an internal subset
# does not match this pattern and is still rejected by ``_BLOCK``.
_LITERAL = rb"""(?:"[^"]*"|'[^']*')"""
_PLAIN_DOCTYPE = re.compile(
    rb"<!DOCTYPE\s+[^\s\[>'\"]+"
    rb"(?:\s+(?:PUBLIC\s+" + _LITERAL + rb"\s+" + _LITERAL + rb"|SYSTEM\s+" + _LITERAL + rb"))?"
    rb"\s*>",
    re.IGNORECASE,
)

# The blocklist matches ASCII bytes, but libxml2 decodes UTF-16, UTF-32,
# EBCDIC and whatever an XML declaration names, so ``<!ENTITY`` re-encoded
# would slip past it. Only UTF-8 (ASCII included) is accepted, plus, for
# files that are pure ASCII, the single-byte encodings that keep ASCII as is
# (old editors wrote ISO-8859-1 or windows-1252 into plain files): those bytes
# decode to the same text the blocklist checks. UTF-7 is not one of them.
_XML_ENCODING = re.compile(rb"""<\?xml[^>]*\bencoding\s*=\s*["']([^"']*)["']""", re.IGNORECASE)
_ASCII_SAFE_ENCODING = re.compile(
    rb"(?:us-)?ascii|iso-8859-(?:[1-9]|1[0-6])|windows-125[0-8]", re.IGNORECASE
)


def _check_utf8(svg_bytes: bytes) -> None:
    try:
        svg_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SvgError("SVG must be saved as UTF-8") from exc
    if b"\x00" in svg_bytes:
        raise SvgError("SVG must be saved as UTF-8")
    match = _XML_ENCODING.search(svg_bytes)
    if not match or match.group(1).lower() in (b"utf-8", b"utf8"):
        return
    if svg_bytes.isascii() and _ASCII_SAFE_ENCODING.fullmatch(match.group(1)):
        return
    raise SvgError("SVG must be saved as UTF-8")


def rsvg_available() -> bool:
    """True if the ``rsvg-convert`` binary is on PATH."""
    return shutil.which("rsvg-convert") is not None


def render_svg_to_png(svg_bytes: bytes, *, width_px: int = 576, timeout: float = 15.0) -> bytes:
    """Render ``svg_bytes`` to a PNG ``width_px`` wide. Returns PNG bytes."""
    if not svg_bytes:
        raise SvgError("empty SVG")
    if len(svg_bytes) > MAX_SVG_BYTES:
        raise SvgError("SVG too large")
    _check_utf8(svg_bytes)
    svg_bytes = _PLAIN_DOCTYPE.sub(b"", svg_bytes)
    if _BLOCK.search(svg_bytes):
        raise SvgError("SVG contains scripts, external references, or DTD entities (not allowed)")

    try:
        proc = subprocess.run(
            [
                "rsvg-convert",
                "--width", str(width_px),
                "--keep-aspect-ratio",
                "--background-color", "white",
                "--format", "png",
            ],
            input=svg_bytes,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise SvgError("SVG rendering timed out") from exc
    except FileNotFoundError as exc:
        raise SvgError("rsvg-convert is not installed") from exc

    if proc.returncode != 0 or not proc.stdout:
        detail = proc.stderr.decode("utf-8", "replace")[:200]
        raise SvgError(f"rsvg-convert failed: {detail}")
    return proc.stdout
