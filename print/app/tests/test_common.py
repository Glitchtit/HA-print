"""Unit tests for shared templating helpers."""
from __future__ import annotations

from escpos.printer import Dummy

from app.templating import shopping_list as list_tpl
from app.templating.common import safe_text


def test_safe_text_swaps_typography_cp858_lacks():
    s = "a – b — c ‒ d − e ‘f’ ‚g′ “h” „i″ j… • k l m"
    out = safe_text(s)
    assert out == "a - b - c - d - e 'f' 'g' \"h\" \"i\" j... * k l m"
    out.encode("cp858")  # strict: raises if anything unprintable is left


def test_safe_text_keeps_characters_cp858_has():
    assert safe_text("äöå é € ½ · Æ") == "äöå é € ½ · Æ"


def test_safe_text_still_strips_tags_and_nbsp():
    assert safe_text(" <b>Maito</b>\xa0 ") == "Maito"


def test_safe_text_folds_letters_cp858_lacks():
    # ł has no base form; á exists in CP858 so it stays.
    assert (
        safe_text("Šampanja, Łosoś, çay, Dvořák")
        == "Sampanja, Łosos, çay, Dvorák"
    )


def test_safe_text_keeps_characters_it_can_already_print():
    assert (
        safe_text("Crème fraîche, jäätelö, Åbo, ½ €")
        == "Crème fraîche, jäätelö, Åbo, ½ €"
    )


def test_safe_text_prints_folded_names():
    p = Dummy()
    p.charcode("CP858")
    list_tpl.render(
        p,
        aisles=[{"label": "Juomat", "items": [{"name": "Šampanja"}]}],
        timestamp="t",
    )
    assert b"?ampanja" not in p.output
    assert b"Sampanja" in p.output


def test_safe_text_keeps_lone_angle_brackets():
    assert safe_text("cook <10 min, drain -> serve") == "cook <10 min, drain -> serve"
    assert safe_text("<b>x</b>") == "x"
