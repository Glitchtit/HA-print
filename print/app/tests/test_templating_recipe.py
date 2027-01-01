"""Unit tests for the recipe templating module."""
from __future__ import annotations

import io
from unittest import mock

from escpos.printer import Dummy
from PIL import Image

from app.templating import recipe as recipe_tpl


def _strip(raw: bytes) -> str:
    """Byte-accurate scrub of ESC/POS control sequences before decoding."""
    out = bytearray()
    i = 0
    while i < len(raw):
        b = raw[i]
        if b == 0x1B:  # ESC + cmd + (optional 1-byte param)
            cmd = raw[i + 1] if i + 1 < len(raw) else 0
            i += 2 if cmd == 0x40 else 3  # ESC @ has no param; everything else 1
        elif b == 0x1D:  # GS + cmd + 1 or 2 param bytes
            cmd = raw[i + 1] if i + 1 < len(raw) else 0
            i += 4 if cmd == 0x56 else 3  # GS V (cut) takes 2 params
        elif b == 0x1C:  # FS + cmd
            i += 2
        elif b in (0x00, 0x07):
            i += 1
        else:
            out.append(b)
            i += 1
    return bytes(out).decode("cp858", errors="replace")


def _render(**kwargs) -> bytes:
    p = Dummy()
    recipe_tpl.render(p, **kwargs)
    return p.output


def _png_bytes(width: int = 200, height: int = 100, color=(120, 80, 200)) -> bytes:
    img = Image.new("RGB", (width, height), color=color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_renders_recipe_without_image():
    out = _render(
        recipe={
            "name": "Mustikkapiirakka",
            "servings": 8,
            "source_url": "https://example.com/p",
            "ingredients": [
                {"amount_needed": 2.0, "unit_abbrev": "dl", "product_name": "mustikoita"},
                {"amount_needed": 1, "unit_abbrev": "kpl", "product_name": "muna", "note": "huoneenlampöinen"},
            ],
            "instructions": ["Lämmitä uuni 200 asteeseen.", "Sekoita ainekset ja paista 30 min."],
        },
    )
    text = out.decode("cp858", errors="replace")
    assert "Mustikkapiirakka" in text
    assert "Servings: 8" in text
    assert "Ingredients" in text and "Steps" in text
    assert "mustikoita" in text and "muna" in text
    assert "huoneenlampöinen" in text or "huoneenlamp" in text  # codepage might mangle ö
    assert "1." in text and "2." in text


def test_renders_recipe_with_image():
    out = _render(
        recipe={"name": "Test", "ingredients": [], "instructions": []},
        image_bytes=_png_bytes(),
    )
    # The image() call emits ESC/POS raster commands — they should be in the
    # output as GS v 0 (1D 76 30) or similar; we don't need to decode them,
    # just confirm they're present.
    assert len(out) > 200
    assert b"Test" in out


def test_step_wraps_long_instructions():
    long_step = "Sekoita kaikki ainekset. " * 8  # long step that needs wrapping
    out = _render(
        recipe={"name": "X", "ingredients": [], "instructions": [long_step]},
        column_width=32,
    )
    text = out.decode("cp858", errors="replace")
    # Find lines in the instructions section (after "Steps")
    idx = text.index("Steps")
    instruction_block = text[idx:]
    body_lines = [l for l in instruction_block.splitlines() if l and "Steps" not in l and "---" not in l]
    # At least 2 lines for a wrapped step
    assert len(body_lines) >= 2


def test_renders_ingredient_with_parent_name():
    out = _render(
        recipe={
            "name": "X",
            "ingredients": [
                {
                    "amount_needed": 100,
                    "unit_abbrev": "g",
                    "product_name": "Atria broileri",
                    "parent_name": "broileri",
                }
            ],
            "instructions": [],
        },
    )
    text = out.decode("cp858", errors="replace")
    assert "broileri" in text  # parent name shown in parens
    assert "100 g" in text or "100g" in text


def test_renders_recipe_with_minimal_data():
    out = _render(recipe={"name": "Bare"})
    text = out.decode("cp858", errors="replace")
    assert "Bare" in text


def test_skips_note_when_it_duplicates_product_name():
    out = _render(
        recipe={
            "name": "X",
            "ingredients": [
                {"product_name": "maito", "note": "maito"},
                {"product_name": "korppujauho", "note": "Korppujauho"},  # case-insensitive
                {"product_name": "kerma", "note": "kerma 2 dl"},  # name is substring of note
            ],
            "instructions": [],
        },
    )
    text = out.decode("cp858", errors="replace")
    # Each product name appears exactly ONCE (after the leading "- ")
    for word in ("maito", "korppujauho", "kerma"):
        assert text.lower().count(word.lower()) == 1, (
            f"{word!r} should appear once but appears "
            f"{text.lower().count(word.lower())} times in:\n{text}"
        )


def test_keeps_prep_part_of_note_that_names_product():
    out = _render(
        recipe={
            "name": "X",
            "ingredients": [
                {"product_name": "Voi", "note": "sulatettu — voi"},
                {"product_name": "Muna", "note": "keltuainen — vatkattu — muna"},
            ],
            "instructions": [],
        },
    )
    text = out.decode("cp858", errors="replace")
    assert "sulatettu" in text
    assert "keltuainen - vatkattu" in text
    assert text.lower().count("voi") == 1, text
    assert text.lower().count("muna") == 1, text


def test_keeps_prep_part_that_only_contains_product_name():
    out = _render(
        recipe={
            "name": "X",
            "ingredients": [
                {"product_name": "Voi", "note": "vuoan voiteluun — voi"},
            ],
            "instructions": [],
        },
    )
    text = out.decode("cp858", errors="replace")
    assert "vuoan voiteluun" in text
    assert " - voi" not in text.lower(), text


def test_keeps_one_part_note_that_contains_product_name():
    out = _render(
        recipe={
            "name": "X",
            "ingredients": [
                {"product_name": "Voi", "note": "vuoan voiteluun"},
                {"product_name": "Porkkana", "note": "kuorittu ja raastettu porkkana"},
                {"product_name": "Sipuli", "note": "iso sipuli"},
                {"product_name": "egg", "note": "raw egg"},
            ],
            "instructions": [],
        },
    )
    text = out.decode("cp858", errors="replace")
    assert "vuoan voiteluun" in text, text
    assert "kuorittu ja raastettu porkkana" in text, text
    assert "iso sipuli" in text, text
    assert "raw egg" in text, text


def test_skips_note_whose_parts_all_duplicate_product():
    out = _render(
        recipe={
            "name": "X",
            "ingredients": [
                {"product_name": "Kuohukerma", "note": "kerma"},
                {"product_name": "Voi", "note": "voi — voi"},
            ],
            "instructions": [],
        },
    )
    text = out.decode("cp858", errors="replace")
    assert text.lower().count("kerma") == 1, text
    assert text.lower().count("voi") == 1, text


def test_keeps_note_when_it_adds_information():
    out = _render(
        recipe={
            "name": "X",
            "ingredients": [
                {"product_name": "muna", "note": "huoneenlampoinen"},
            ],
            "instructions": [],
        },
    )
    text = out.decode("cp858", errors="replace")
    assert "muna" in text
    assert "huoneenlampoinen" in text


RASTER_HEADER = b"\x1dv0"  # GS v 0 — python-escpos bitImageRaster output


def test_prints_qr_code_for_source_url():
    out = _render(
        recipe={
            "name": "QR",
            "source_url": "https://example.com/reseptit/mustikkapiirakka",
            "ingredients": [],
            "instructions": [],
        },
    )
    # No hero image was given, so the only raster block is the QR code.
    assert out.count(RASTER_HEADER) >= 1
    # The URL text is still printed as a fallback under the QR.
    assert b"https://example.com/reseptit/mustikkapiirakka" in out


def test_qr_code_keeps_source_url_unchanged():
    # The printer lacks some letters; safe_text() folds them for the printed
    # fallback text, but the QR code must encode the recipe's own URL.
    with mock.patch.object(Dummy, "qr", autospec=True) as qr:
        _render(
            recipe={
                "name": "QR",
                "source_url": "https://example.com/recettes/bœuf-Škoda",
                "ingredients": [],
                "instructions": [],
            },
        )
    assert qr.call_args.args[1] == "https://example.com/recettes/bœuf-Škoda"


def test_no_qr_code_without_source_url():
    out = _render(recipe={"name": "NoQR", "ingredients": [], "instructions": []})
    assert RASTER_HEADER not in out


def test_no_qr_code_for_non_http_source():
    out = _render(
        recipe={"name": "Book", "source_url": "Mummon keittokirja s. 12", "ingredients": [], "instructions": []},
    )
    assert RASTER_HEADER not in out
    assert b"Mummon keittokirja" in out


def test_qr_code_prints_before_footer():
    out = _render(
        recipe={"name": "Order", "source_url": "https://example.com/r", "ingredients": [], "instructions": []},
        footer_text="Hyvaa ruokahalua",
    )
    assert out.index(RASTER_HEADER) < out.index(b"Hyvaa ruokahalua")


def test_amount_needed_used_when_amount_key_is_none():
    # Shape produced by PrintRecipeRequest.model_dump(): every alias present,
    # the unused ones None.
    out = _render(
        recipe={
            "name": "X",
            "ingredients": [
                {
                    "name": None, "product_name": "maito",
                    "amount": None, "amount_needed": 5,
                    "unit": None, "unit_abbrev": "dl",
                    "parent_name": None, "note": None,
                }
            ],
            "instructions": [],
        },
    )
    text = out.decode("cp858", errors="replace")
    assert "5 dl maito" in text


def test_to_taste_ingredients_print_to_taste_instead_of_zero():
    out = _render(recipe={"name": "X", "ingredients": [{"name": "Suola", "amount": 0, "unit": "rs"}],
                          "instructions": []})
    text = out.decode("cp858", errors="replace")
    assert "- Suola (to taste)" in text
    assert "0 rs" not in text


def test_long_title_wraps_at_word_breaks():
    title = "Slow roasted tomato and garlic soup with basil oil and crunchy sourdough croutons"
    out = _render(recipe={"name": title, "ingredients": [], "instructions": []})
    text = _strip(out)
    title_lines = [
        l for l in text.splitlines()
        if any(w in l.split() for w in title.split())
    ]
    # A ~75-char title does not fit one 48-column line: it must wrap.
    assert len(title_lines) > 1, f"expected wrapped title, got: {title_lines!r}"
    # No line overflows the default column width.
    for line in title_lines:
        assert len(line) <= 48, f"title line too long ({len(line)}): {line!r}"
    # Every word of the title appears whole on some line (nothing split mid-word).
    for word in title.split():
        assert any(word in line.split() for line in title_lines), (
            f"word {word!r} not found whole in title lines {title_lines!r}"
        )


def test_typographic_characters_do_not_print_as_question_marks():
    p = Dummy()
    p.charcode("CP858")
    recipe_tpl.render(
        p,
        recipe={
            "name": "“Hyvää” pullaa",
            "ingredients": [{"amount_needed": 1, "unit_abbrev": "tl", "product_name": "kardemumma ‘jauhettu’"}],
            "instructions": ["Lisää 1–2 tl “x”…"],
        },
    )
    out = p.output
    assert b"?" not in out
    text = out.decode("cp858", errors="replace")
    assert '"Hyvää" pullaa' in text
    assert "'jauhettu'" in text
    assert '1-2 tl "x"...' in text


def test_no_ingredients_heading_when_there_are_no_ingredients():
    out = _render(
        recipe={
            "name": "X",
            "ingredients": [],
            "instructions": ["Lämmitä uuni 200 asteeseen."],
        },
    )
    text = _strip(out)
    assert "Ingredients" not in text
    assert "Steps" in text
    assert "Lämmitä uuni" in text


def test_no_steps_heading_when_there_are_no_instructions():
    out = _render(
        recipe={
            "name": "X",
            "ingredients": [{"amount_needed": 1, "unit_abbrev": "dl", "product_name": "maito"}],
            "instructions": [],
        },
    )
    text = _strip(out)
    assert "Steps" not in text
    assert "Ingredients" in text
    assert "maito" in text


def test_no_steps_heading_when_instructions_are_all_blank():
    out = _render(
        recipe={
            "name": "X",
            "ingredients": [{"product_name": "maito"}],
            "instructions": ["", "   ", "  "],
        },
    )
    text = _strip(out)
    assert "Steps" not in text
    assert "Ingredients" in text
