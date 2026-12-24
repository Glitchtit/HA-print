"""Raise the add-on's own reason for a refused print instead of httpx's status text."""
from __future__ import annotations

import httpx


def raise_for_error(r: httpx.Response) -> None:
    """Raise RuntimeError carrying the add-on's detail when it refused the print."""
    if r.status_code < 400:
        return
    try:
        body = r.json()
    except ValueError:
        body = None
    if isinstance(body, dict):
        detail = body.get("detail")
        if isinstance(detail, str) and detail.strip():
            raise RuntimeError(detail)
    text = r.text.strip()
    is_html = "text/html" in r.headers.get("content-type", "") or text.startswith("<")
    if text and not is_html:
        raise RuntimeError(text)
    raise RuntimeError(f"HTTP {r.status_code} {r.reason_phrase}")
