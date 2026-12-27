"""Unit tests for shared templating helpers."""
from __future__ import annotations

import pytest
from escpos.printer import Dummy

from app.templating import shopping_list as list_tpl
from app.templating.common import safe_text


@pytest.mark.parametrize(
    ("ch", "expected"),
    [
        ("œ", "oe"),
        ("Œ", "OE"),
        ("ł", "l"),
        ("Ł", "L"),
        ("đ", "d"),
        ("Đ", "D"),
        ("ı", "i"),
        ("ẞ", "SS"),
        ("⅓", "1/3"),
        ("⅔", "2/3"),
        ("⅛", "1/8"),
        ("⅜", "3/8"),
        ("⅝", "5/8"),
        ("⅞", "7/8"),
    ],
)
def test_safe_text_folds_letters_and_fractions_cp858_lacks(ch, expected):
    out = safe_text(ch)
    assert out == expected
    out.encode("cp858")  # strict: raises if anything unprintable is left


def test_safe_text_folds_words_with_letters_cp858_lacks():
    assert safe_text("Bœuf bourguignon") == "Boeuf bourguignon"
    assert safe_text("Œuvre, Đorđe") == "OEuvre, Dorde"


def test_safe_text_keeps_letters_and_fractions_cp858_has():
    assert safe_text("äöåÄÖÅß½¼¾æø") == "äöåÄÖÅß½¼¾æø"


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
    # Ł has no base form and is folded via _ASCII_TYPOGRAPHY; á exists in
    # CP858 so it stays.
    assert (
        safe_text("Šampanja, Łosoś, çay, Dvořák")
        == "Sampanja, Losos, çay, Dvorák"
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
