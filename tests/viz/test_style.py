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


# -- themes (svg-and-print-theme) -----------------------------------------------------------------
def _luminance(hex_color):
    def channel(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(c) for c in style._rgb(hex_color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast_on_white(hex_color, opacity=1.0):
    """WCAG contrast ratio against white of ``hex_color`` drawn at ``opacity`` on white."""
    blended = style._hex(opacity * style._rgb(hex_color) + (1 - opacity) * 255)
    return 1.05 / (_luminance(blended) + 0.05)


def test_screen_palette_is_the_old_look():
    p = style.SCREEN
    assert (p.background, p.text, p.axes, p.lines, p.equipotentials, p.force, p.point) == \
        ("#000000", style.TEXT_COLOR, style.AXES_COLOR, style.LINE_COLOR,
         style.EQUIPOTENTIAL_COLOR, style.FORCE_COLOR, style.POINT_COLOR)
    assert p.magnitude_ramp == style.MAGNITUDE_RAMP
    for t in (0, 0.3, 1):
        assert p.magnitude_color(t) == style.magnitude_color(t)


def test_print_palette_is_readable_on_white():
    p = style.PRINT
    assert p.background == "#FFFFFF" and p.text == "#000000" and p.point == "#000000"
    field = style.FIELD_OPACITY
    for name, color, opacity in [("text", p.text, 1), ("axes", p.axes, 1), ("force", p.force, 1),
                                 ("lines", p.lines, field), ("equipotentials", p.equipotentials,
                                                             field)]:
        assert _contrast_on_white(color, opacity) >= 3, name
    # the weak end of the vector ramp may be lighter; from the middle on it is readable
    for color in p.magnitude_ramp[1:]:
        assert _contrast_on_white(color) >= 3, color
    # strong vectors are dark on white
    assert _luminance(p.magnitude_ramp[-1]) < _luminance(p.magnitude_ramp[0])


@pytest.mark.parametrize("value", [1, -1, 0])
@pytest.mark.parametrize("scale", [None, 1.0])
def test_charges_keep_their_colours_in_print(value, scale):
    assert style.PRINT.charge_color(value, scale) == style.charge_color(value, scale)


def test_theme_words_and_setting(monkeypatch):
    assert style.resolve_theme("screen") == "screen"
    assert style.resolve_theme("print") == "print"
    assert style.resolve_theme(None) == "screen"
    monkeypatch.setattr(settings, "theme", "print")
    assert style.resolve_theme(None) == "print"
    assert style.resolve_theme("screen") == "screen"


@pytest.mark.parametrize("value", ["dark", 1, True, "Print"])
def test_wrong_theme(value):
    with pytest.raises(InvalidInputError, match=r'"screen".*"print"'):
        style.resolve_theme(value)


@pytest.mark.parametrize("value", [None, "dark"])
def test_wrong_theme_setting(monkeypatch, value):
    monkeypatch.setattr(settings, "theme", value)
    with pytest.raises(InvalidInputError, match=r"fieldlab\.settings\.theme"):
        style.resolve_theme(None)
