"""On-screen text: Pango words in Serbian Cyrillic or Latin, LaTeX symbols (system-view spec
"Serbian text on screen"; design D13)."""

import pytest

from fieldlab.viz import style
from fieldlab.viz.labels import template_parts, title_parts

pytestmark = pytest.mark.viz

SYMBOLS = {"name": "Q_{3}", "axis": "z", "value": "0"}


def _expected_pieces(parts):
    return sum(1 for kind, content in parts if kind != "text" or content.strip())


@pytest.mark.parametrize("alphabet", ["cyrillic", "latin"])
@pytest.mark.parametrize("key", sorted(style.TEXTS["cyrillic"]))
def test_every_text_builds(alphabet, key):
    from fieldlab.viz.scene import rich_text

    parts = template_parts(style.TEXTS[alphabet][key], **SYMBOLS)
    mob = rich_text(parts)
    assert mob.width > 0
    assert len(mob) == _expected_pieces(parts)
    placeholders = style.TEXTS[alphabet][key].count("{")
    assert sum(1 for kind, _ in parts if kind == "math") == placeholders


@pytest.mark.parametrize("title, formulas", [
    ("Ђачки задатак: сила на $Q_3$ — Љ, Њ, Џ, ћ, ј", 1),
    ("Električno polje dve čestice — šema", 0),
])
def test_titles_with_serbian_letters(title, formulas):
    from fieldlab.viz.scene import TITLE_SIZE, rich_text

    parts = title_parts(title)
    mob = rich_text(parts, TITLE_SIZE)
    assert mob.width > 0
    assert len(mob) == _expected_pieces(parts)
    assert sum(1 for kind, _ in parts if kind == "math") == formulas


def test_text_and_symbols_share_a_baseline():
    # "ab" and "x" have no descenders: their bottoms lie on the baseline. "Q_3" and "gj" reach
    # below it, which must not lift the other pieces.
    from fieldlab.viz.scene import rich_text

    mob = rich_text(title_parts("ab $x$ gj $Q_3$ ab"), 48)
    ab, x, _, _, ab2 = mob
    assert abs(ab.get_bottom()[1] - x.get_bottom()[1]) < 0.02
    assert abs(ab.get_bottom()[1] - ab2.get_bottom()[1]) < 0.01


def test_markers_are_removed():
    from fieldlab.viz.scene import rich_text

    text, formula = rich_text([("text", "Тачка"), ("math", "A")])
    assert len(text) == len("Тачка")
    assert len(formula) == 1      # MathTex keeps only the formula's own part
