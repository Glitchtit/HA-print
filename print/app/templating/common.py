"""Shared helpers for receipt rendering."""
from __future__ import annotations

import re
import textwrap
import unicodedata
from datetime import datetime


def divider(width: int = 48, char: str = "-") -> str:
    return char * width


def wrap(text: str, width: int = 46) -> list[str]:
    """Word-wrap a paragraph, preserving manual line breaks."""
    out: list[str] = []
    for line in (text or "").splitlines() or [""]:
        if not line.strip():
            out.append("")
            continue
        pieces = textwrap.wrap(
            line,
            width=width,
            break_long_words=True,
            break_on_hyphens=False,
        )
        out.extend(pieces or [""])
    return out


def fmt_amount(amount: float | int | None) -> str:
    """Pretty-format a quantity, stripping trailing zeros."""
    if amount is None:
        return ""
    try:
        v = float(amount)
    except (ValueError, TypeError):
        return str(amount)
    if v == int(v):
        return str(int(v))
    return f"{v:.2f}".rstrip("0").rstrip(".")


def qty_unit(amount: float | int | None, unit: str | None) -> str:
    a = fmt_amount(amount)
    u = (unit or "").strip()
    if a and u:
        return f"{a} {u}"
    return a or u


def now_stamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


# Typographic characters and letters/fractions CP858 lacks and NFKD cannot
# fold; python-escpos would print each as "?".
_ASCII_TYPOGRAPHY = str.maketrans({
    "\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2013": "-", "\u2014": "-", "\u2212": "-",
    "\u2018": "'", "\u2019": "'", "\u201a": "'", "\u2032": "'",
    "\u201c": '"', "\u201d": '"', "\u201e": '"', "\u2033": '"',
    "\u2026": "...",
    "\u2022": "*",
    "\u2009": " ", "\u202f": " ",
    # Letters CP858 lacks and NFKD cannot fold.
    "\u0153": "oe", "\u0152": "OE",
    "\u0142": "l", "\u0141": "L",
    "\u0111": "d", "\u0110": "D",
    "\u0131": "i",
    "\u1e9e": "SS",
    # Fractions CP858 lacks.
    "\u2153": "1/3", "\u2154": "2/3",
    "\u215b": "1/8", "\u215c": "3/8", "\u215d": "5/8", "\u215e": "7/8",
})


def _fold_cp858(s: str) -> str:
    """Replace characters CP858 cannot encode with their base letter (Š -> S,
    ř -> r). Characters with no base form, and letters CP858 has, stay as they
    are."""
    out = []
    for ch in s:
        try:
            ch.encode("cp858")
            out.append(ch)
            continue
        except UnicodeEncodeError:
            pass
        base = "".join(
            c for c in unicodedata.normalize("NFKD", ch) if not unicodedata.combining(c)
        )
        try:
            base.encode("cp858")
            out.append(base)
        except UnicodeEncodeError:
            out.append(ch)
    return "".join(out)


def safe_text(s: object) -> str:
    """Return a string suitable for ESC/POS — strip HTML tags defensively and
    swap dashes, curly quotes and the like for characters CP858 has."""
    if s is None:
        return ""
    out = re.sub(r"</?[A-Za-z][^<>]*>", "", str(s))
    return _fold_cp858(out.replace("\xa0", " ").translate(_ASCII_TYPOGRAPHY)).strip()
