"""Render a recipe onto an escpos printer-like object.

Includes optional hero image rendering via Pillow (downscale → 1-bit dither)
and a QR code for the recipe's source URL at the bottom.
Text styles for title / header / item / note come from the caller — defaults
target a dense layout where the body text is in Font B (small) and the title
is bold double-height.
"""
from __future__ import annotations

import logging
import re
import textwrap
from typing import Any

from ..imaging import prepare_image
from .common import divider, fmt_amount, safe_text
from .style import TextStyle

logger = logging.getLogger(__name__)

_UNIT_WORDS = frozenset("g kg mg l dl cl ml rkl tl kpl prk pkt pss tlk rs plo n noin ca".split())


def render(
    printer,
    *,
    recipe: dict[str, Any],
    image_bytes: bytes | None = None,
    column_width: int = 48,
    image_impl: str = "bitImageRaster",
    image_width_px: int = 384,
    title_style: TextStyle | None = None,
    header_style: TextStyle | None = None,
    item_style: TextStyle | None = None,
    note_style: TextStyle | None = None,
    header_text: str | None = None,
    footer_text: str | None = None,
    qr_size: int = 6,
) -> dict[str, int]:
    """Render a recipe. Returns a small summary dict."""
    name = safe_text(recipe.get("name") or "Recipe")
    servings = recipe.get("servings")
    ingredients = recipe.get("ingredients") or []
    instructions = recipe.get("instructions") or []

    title_style = title_style or TextStyle.parse("a1x2-bold")
    header_style = header_style or TextStyle.parse("a-bold-underline")
    item_style = item_style or TextStyle.parse("b")
    note_style = note_style or TextStyle.parse("b")

    # ── Optional user header (e.g. household name) ─────────────────────────
    if header_text:
        printer.set(align="center")
        note_style.apply(printer)
        nw = note_style.width_chars(column_width)
        for line in textwrap.wrap(safe_text(header_text), width=nw) or [""]:
            printer.text(line + "\n")
        TextStyle().apply(printer)
        printer.set(align="left")
        printer.text("\n")

    # ── Hero image (optional) ──────────────────────────────────────────────
    if image_bytes:
        try:
            img = prepare_image(image_bytes, target_width=image_width_px, mode="dither")
            printer.set(align="center")
            printer.image(img, impl=image_impl, center=False)
            printer.set(align="left")
            printer.text("\n")
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to render hero image: %s", exc)

    # ── Title block ────────────────────────────────────────────────────────
    printer.set(align="center")
    title_style.apply(printer)
    tw = title_style.width_chars(column_width)
    for line in textwrap.wrap(name, width=tw) or [""]:
        printer.text(line + "\n")
    TextStyle().apply(printer)  # reset
    printer.set(align="center")
    if servings is not None:
        printer.text(f"Servings: {fmt_amount(servings)}\n")
    printer.set(align="left")

    # The body is laid out in `item_style` (Font B by default). Compute the
    # effective body wrap width once.
    body_width = item_style.width_chars(column_width)

    item_style.apply(printer)
    printer.text(divider(body_width) + "\n")
    TextStyle().apply(printer)

    # ── Ingredients ────────────────────────────────────────────────────────
    # An empty list prints no heading at all — only the divider above it.
    if ingredients:
        header_style.apply(printer)
        printer.text("Ingredients\n")
        TextStyle().apply(printer)

        for ing in ingredients:
            _render_ingredient(
                printer, ing,
                column_width=column_width,
                item_style=item_style, note_style=note_style,
            )

        item_style.apply(printer)
        printer.text(divider(body_width) + "\n")
        TextStyle().apply(printer)

    # ── Instructions ───────────────────────────────────────────────────────
    # Blank steps are skipped below, so only count steps that have text.
    if any(safe_text(step) for step in instructions):
        header_style.apply(printer)
        printer.text("Steps\n")
        TextStyle().apply(printer)

        item_style.apply(printer)
        for i, step in enumerate(instructions, start=1):
            body = safe_text(step)
            if not body:
                continue
            prefix = f"{i}. "
            wrapped = textwrap.wrap(body, width=body_width - len(prefix)) or [""]
            first, *rest = wrapped
            printer.text(prefix + first + "\n")
            indent = " " * len(prefix)
            for cont in rest:
                printer.text(indent + cont + "\n")
            printer.text("\n")

    # ── Source: QR code (scannable) + URL text (fallback) ──────────────────
    # The QR code must encode the recipe's own URL, not the folded version
    # safe_text() produces for the printer — the printer lacks some letters,
    # but a scanner reads them fine.
    raw_src = str(recipe.get("source_url") or "").strip()
    if raw_src:
        printer.set(align="center")
        if _is_web_url(raw_src):
            try:
                # Software-rendered QR (python-escpos → qrcode → raster). The
                # `center` flag needs a profile media width we don't have, so
                # centre via ESC a like the hero image above.
                printer.qr(raw_src, size=qr_size, center=False, image_arguments={"impl": image_impl})
            except Exception as exc:  # noqa: BLE001
                logger.warning("Failed to render source QR code: %s", exc)
        note_style.apply(printer)
        note_width = note_style.width_chars(column_width)
        src = safe_text(raw_src)  # printable form of the URL, for the fallback
        for line in textwrap.wrap(src, width=note_width) or [""]:
            printer.text(line + "\n")
        TextStyle().apply(printer)
        printer.set(align="left")

    # ── Optional user footer ───────────────────────────────────────────────
    if footer_text:
        printer.text("\n")
        printer.set(align="center")
        note_style.apply(printer)
        nw = note_style.width_chars(column_width)
        for line in textwrap.wrap(safe_text(footer_text), width=nw) or [""]:
            printer.text(line + "\n")
        TextStyle().apply(printer)
        printer.set(align="left")

    TextStyle().apply(printer)  # reset for cut/feed
    return {
        "ingredients_printed": len(ingredients),
        "steps_printed": len(instructions),
        "image_printed": 1 if image_bytes else 0,
    }


def _is_web_url(s: str) -> bool:
    """Only http(s) sources get a QR code — a cookbook page reference does not."""
    return s.lower().startswith(("http://", "https://"))


def _render_ingredient(
    printer,
    ing: dict[str, Any],
    *,
    column_width: int,
    item_style: TextStyle,
    note_style: TextStyle,
) -> None:
    # Callers use either HA-print's names (amount/unit) or HA-recipes' names
    # (amount_needed/unit_abbrev). After pydantic's model_dump() *both* keys are
    # present with the unused one None, so pick by value, not by key presence.
    amount = ing.get("amount")
    if amount is None:
        amount = ing.get("amount_needed")
    unit = ing.get("unit")
    if unit is None:
        unit = ing.get("unit_abbrev")
    name = safe_text(ing.get("name") or ing.get("product_name") or "")
    parent = safe_text(ing.get("parent_name") or "")
    note = safe_text(ing.get("note") or "")

    qty = ""
    a = fmt_amount(amount)
    u = (unit or "").strip()
    to_taste = a == "0"  # HA-recipes stores "to taste" as amount 0
    if to_taste:
        qty = ""
    elif a and u:
        qty = f"{a} {u}"
    elif a:
        qty = a

    item_style.apply(printer)
    body_width = item_style.width_chars(column_width)

    prefix = f"- {qty} " if qty else "- "
    suffix = f" ({parent})" if parent else ""
    if to_taste:
        suffix += " (to taste)"
    body = name + suffix
    body_budget = max(8, body_width - len(prefix))

    lines = textwrap.wrap(body, width=body_budget, break_long_words=True) or [""]
    printer.text(prefix + lines[0] + "\n")
    indent = " " * len(prefix)
    for cont in lines[1:]:
        printer.text(indent + cont + "\n")

    # HA-recipes often stores the original ingredient text in `note` and the
    # matched product in `product_name`; drop the parts that only repeat it.
    if note:
        note = _note_to_print(note, name, parent)
    if note:
        note_style.apply(printer)
        note_width = note_style.width_chars(column_width)
        for nl in textwrap.wrap(note, width=note_width - 4) or [""]:
            printer.text("    " + nl + "\n")
        item_style.apply(printer)


def _note_to_print(note: str, name: str, parent: str) -> str:
    """HA-recipes joins a note as "<prep> — <generic name>"; keep only the parts
    that add something, i.e. those that are not a duplicate of the product.
    safe_text() has already turned the em dash into " - " (CP858 has no em
    dash), so that is the separator here, both for splitting and rejoining.
    Only the last part (or the whole note when it has just one part) may be
    dropped for merely containing the product name; the earlier parts are prep
    instructions and are dropped only when they are exactly the product name.
    A last part is also dropped when it is just the product name as a whole
    word plus amount leftovers ("kerma 2 dl"), but not when the rest of the
    part adds wording of its own ("vuoan voiteluun" for "Voi")."""
    parts = [p.strip() for p in note.split(" - ")]
    last = len(parts) - 1
    return " - ".join(
        p
        for i, p in enumerate(parts)
        if p
        and not _note_is_duplicate(p, name, parent, loose=(i == last))
    )


def _note_is_duplicate(
    note: str, name: str, parent: str, loose: bool = True
) -> bool:
    n = note.strip().lower()
    if not n:
        return True
    name_l = (name or "").strip().lower()
    parent_l = (parent or "").strip().lower()
    if not name_l and not parent_l:
        return False
    if not loose:
        return n == name_l or n == parent_l
    if n == name_l or n == parent_l or n in name_l:
        return True
    if name_l and _only_name_and_amount(n, name_l):
        return True
    return bool(parent_l) and _only_name_and_amount(n, parent_l)


def _only_name_and_amount(n: str, word: str) -> bool:
    """True when `n` is `word` as a whole word plus nothing that adds wording.

    Every whitespace-separated token left after removing the word must either
    contain a digit or be a known unit word from `_UNIT_WORDS`, so amount and
    unit leftovers such as "2 dl", "1 rkl" or "200 g" are tolerated while real
    prep wording — short words like "iso" or "hot" included — is kept.
    """
    pattern = r"\b" + re.escape(word) + r"\b"
    if not re.search(pattern, n):
        return False
    rest = re.sub(pattern, " ", n)
    return all(
        any(c.isdigit() for c in tok) or tok.strip(".,()") in _UNIT_WORDS
        for tok in rest.split()
    )
