"""Looks and sizes in viz/style.py (sizes-and-opacity design D1, D4); no manim needed."""

import math
import subprocess
import sys

import pytest

from fieldlab import settings
from fieldlab.errors import InvalidInputError
from fieldlab.viz import style


def test_default_look_hierarchy():
    # names and forces first, the field second, values and ticks last
    assert style.NAME_SIZE == 30 and style.TITLE_SIZE == 30 and style.LEGEND_SIZE == 13
    assert style.AXIS_LABEL_SIZE == 18 and style.TICK_SIZE == 14 and style.VALUE_SIZE == 13
    assert style.NAME_SIZE > 2 * style.VALUE_SIZE
    w = style.WIDTHS
    assert (w["vectors"], w["lines"], w["equipotentials"], w["forces"], w["components"]) == \
        (3, 2, 1.2, 8, 4)
    assert w["equipotentials"] < w["lines"] < w["forces"]
    assert style.POINT_CHARGE_RADIUS == 0.015
    assert style.FORCE_COLOR == "#E040FB"            # magenta, apart from every other colour


def test_style_does_not_import_manim():
    code = "import sys, fieldlab.viz.style; assert 'manim' not in sys.modules"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr


@pytest.mark.parametrize(("word", "factor"), [("small", 0.8), ("medium", 1.0), ("large", 1.25)])
def test_text_size_words(word, factor):
    assert style.text_scale(word) == factor


@pytest.mark.parametrize(("word", "factor"), [("thin", 0.6), ("normal", 1.0), ("thick", 1.6)])
def test_width_words(word, factor):
    assert style.width_scale(word) == factor


def test_numbers_at_the_range_ends():
    assert style.text_scale(0.5) == 0.5 and style.text_scale(3) == 3.0
    assert style.width_scale(0.25) == 0.25 and style.width_scale(4) == 4.0
    assert style.check_opacity(1) == 1.0 and style.check_opacity(1e-3) == 1e-3
    for wrong in (0.499, 3.001):
        with pytest.raises(InvalidInputError):
            style.text_scale(wrong)
    for wrong in (0.249, 4.001):
        with pytest.raises(InvalidInputError):
            style.width_scale(wrong)
    for wrong in (0, -0.1, 1.001):
        with pytest.raises(InvalidInputError):
            style.check_opacity(wrong)


@pytest.mark.parametrize("wrong", [True, False, "huge", float("nan"), float("inf"), 0, None, [1]])
def test_wrong_text_size_lists_words_and_range(wrong):
    with pytest.raises(InvalidInputError) as err:
        style.text_scale(wrong)
    message = str(err.value)
    assert all(f'"{w}"' in message for w in ("small", "medium", "large"))
    assert "0.5 to 3" in message and "text_size" in message


@pytest.mark.parametrize("wrong", [True, "bold", float("nan"), float("inf"), 0])
def test_wrong_width_lists_words_and_range(wrong):
    with pytest.raises(InvalidInputError) as err:
        style.width_scale(wrong)
    message = str(err.value)
    assert all(f'"{w}"' in message for w in ("thin", "normal", "thick"))
    assert "0.25 to 4" in message


@pytest.mark.parametrize("wrong", [True, "half", float("nan"), float("inf"), 0])
def test_wrong_opacity_names_the_range(wrong):
    with pytest.raises(InvalidInputError) as err:
        style.check_opacity(wrong)
    assert "greater than 0 and at most 1" in str(err.value)


def test_text_size_from_the_settings(monkeypatch):
    assert settings.text_size == "medium"
    monkeypatch.setattr(settings, "text_size", "small")
    assert style.resolve_text_size(None) == 0.8
    assert style.resolve_text_size("large") == 1.25          # the argument wins
    monkeypatch.setattr(settings, "text_size", "huge")
    with pytest.raises(InvalidInputError, match=r"fieldlab\.settings\.text_size"):
        style.resolve_text_size(None)
    assert math.isclose(style.resolve_text_size(2), 2.0)
