"""Colours, sizes, colour ramps, on-screen texts in both alphabets, SI number formatting
(design D10, D13). Nothing here imports manim.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

import numpy as np

from fieldlab.errors import InvalidInputError

# -- colours --------------------------------------------------------------------------------------
POSITIVE = "#E53935"
NEGATIVE = "#1E88E5"
NEUTRAL = "#9E9E9E"
AXES_COLOR = "#BDBDBD"
LINE_COLOR = "#FFD54F"
EQUIPOTENTIAL_COLOR = "#4DD0E1"
#: Magenta: no other colour in the picture is near it (sizes-and-opacity design D1).
FORCE_COLOR = "#E040FB"
POINT_COLOR = "#FFFFFF"
TEXT_COLOR = "#FFFFFF"
#: Field strength ramp, weak → strong (violet → yellow; light enough on a black background).
MAGNITUDE_RAMP = ("#7B5EA7", "#3B7DD8", "#21A68C", "#8CD150", "#FDE725")


# -- themes (svg-and-print-theme design D2, D3) ---------------------------------------------------
@dataclass(frozen=True)
class Palette:
    """The colours a view is drawn in. Only colours differ between themes: sizes, widths,
    opacities and positions are the same."""

    name: str
    background: str
    text: str
    axes: str
    lines: str
    equipotentials: str
    force: str
    point: str
    magnitude_ramp: tuple[str, ...]
    positive: str = POSITIVE
    negative: str = NEGATIVE
    neutral: str = NEUTRAL

    def charge_color(self, value: float, scale: float | None = None) -> str:
        """Red for positive, blue for negative, grey for zero (see :func:`charge_color`)."""
        return charge_color(value, scale, self)

    def magnitude_color(self, t: float) -> str:
        """Colour of a field vector at ``t`` ∈ [0, 1] (weak → strong)."""
        return ramp(self.magnitude_ramp, t)


#: Light text and lines on black: the look of every picture before themes existed.
SCREEN = Palette("screen", background="#000000", text=TEXT_COLOR, axes=AXES_COLOR,
                 lines=LINE_COLOR, equipotentials=EQUIPOTENTIAL_COLOR, force=FORCE_COLOR,
                 point=POINT_COLOR, magnitude_ramp=MAGNITUDE_RAMP)
#: For paper: white background, black text, and colours with at least 3:1 contrast on white at
#: the opacity they are drawn with (field lines and equipotentials at FIELD_OPACITY). Strong field
#: vectors are dark, as they are bright on black (viridis, light → dark).
PRINT = Palette("print", background="#FFFFFF", text="#000000", axes="#616161",
                lines="#8D5E00", equipotentials="#006E78", force="#9C27B0", point="#000000",
                magnitude_ramp=("#35B779", "#1F9E89", "#26828E", "#3E4A89", "#440154"))
THEMES: dict[str, Palette] = {"screen": SCREEN, "print": PRINT}

# -- the default look (sizes-and-opacity design D1) -----------------------------------------------
# Text in Manim font points, lines in Manim stroke widths. Names and forces stand out; the field
# comes second; values and ticks last.
NAME_SIZE = 30          # source and point names, force labels
TITLE_SIZE = 30
LEGEND_SIZE = 13
AXIS_LABEL_SIZE = 18    # x [mm]
TICK_SIZE = 14
VALUE_SIZE = 13         # potentials on equipotentials
WIDTHS = {"vectors": 3.0, "lines": 2.0, "equipotentials": 1.2, "forces": 8.0, "components": 4.0}

# -- how parts are drawn, in scene units (the frame is 8 high) or Manim stroke widths; shared by the
# Manim scene (.scene) and the drawing on a web page (.online) ------------------------------------
AXIS_WIDTH = 2.0
BODY_WIDTH = 7.0               # line charges
TICK_HALF_LENGTH = 0.06
TICK_LABEL_GAP = 2.5           # in half tick lengths beyond the tick's end, times the text size
AXIS_LABEL_GAP = 0.45          # from the axis's end, times the text size
AXIS_TIP_RATIO = 0.03          # an axis's arrowhead, as a part of the axis
#: Manim's default arrow tip length, which also caps a tip (a thick layer needs longer ones).
ARROW_TIP_LENGTH = 0.35
VECTOR_TIP_RATIO = 0.35        # a field vector's head, as a part of the vector
FORCE_TIP = 0.3
COMPONENT_TIP = 0.18
LINE_ARROW = 0.025             # a field line's arrowhead, as a part of the region's size
FORCE_LABEL_REACH = 1.12       # a force's label, along the arrow from its start
ZERO_FORCE_LABEL = 0.06        # "F = 0" above the body, as a part of the region's size
POINT_DOT_RADIUS = 0.05
POINT_LABEL_OFFSET = 0.04      # a point's label beside its dot, as a part of the region's size
#: label offsets around a marked point, in the order tried, as signs along the two axes of the
#: picture's plane (x and y in 3D)
POINT_LABEL_SIGNS = ((1, 1), (-1, 1), (1, -1), (-1, -1))
MESH_OPACITY = 0.8             # surface charges let the field behind them show
BODY_CLEARANCE = 0.25          # no tick value closer than this to a charge

#: Height of one font point's em in scene units, as Manim draws LaTeX and Pango text.
TEX_EM = 0.01038
TEXT_EM = 0.0139

# -- controls: words and factors (sizes-and-opacity design D4) -----------------------------------
#: ``text_size=``: a word, or a number in TEXT_SIZE_RANGE; scales every text size above.
TEXT_SIZES = {"small": 0.8, "medium": 1.0, "large": 1.25}
TEXT_SIZE_RANGE = (0.5, 3.0)
#: A layer's ``width=``: a word, or a number in LINE_WIDTH_RANGE; scales its WIDTHS entry.
LINE_WIDTHS = {"thin": 0.6, "normal": 1.0, "thick": 1.6}
LINE_WIDTH_RANGE = (0.25, 4.0)
#: The default opacity of field lines and equipotentials: the field stays in the background so
#: the charges and forces stand out (the user's review; ``opacity=1`` draws them solid).
FIELD_OPACITY = 0.7


def _words(words: dict[str, float]) -> str:
    return ", ".join(f'"{w}"' for w in words)


def _factor(value, words: dict[str, float], bounds: tuple[float, float], where: str) -> float:
    """A word's factor, or a number checked against ``bounds`` (both ends included)."""
    lo, hi = bounds
    problem = (f'{where} must be one of {_words(words)} or a number from {lo:g} to {hi:g}; '
               f"got {value!r}")
    if isinstance(value, bool):
        raise InvalidInputError(problem)
    if isinstance(value, str):
        if value in words:
            return words[value]
        raise InvalidInputError(problem)
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise InvalidInputError(problem) from None
    if not math.isfinite(number) or not lo <= number <= hi:
        raise InvalidInputError(problem)
    return number


def text_scale(value, where: str = "text_size") -> float:
    """The factor for a text size: ``"small"`` 0.8, ``"medium"`` 1, ``"large"`` 1.25, or a
    number from 0.5 to 3."""
    return _factor(value, TEXT_SIZES, TEXT_SIZE_RANGE, where)


def width_scale(value, where: str = "width") -> float:
    """The factor for a layer's line width: ``"thin"`` 0.6, ``"normal"`` 1, ``"thick"`` 1.6, or
    a number from 0.25 to 4."""
    return _factor(value, LINE_WIDTHS, LINE_WIDTH_RANGE, where)


def check_opacity(value, where: str = "opacity") -> float:
    """An opacity: a number greater than 0 and at most 1 (1 is solid)."""
    problem = (f"{where} must be a number greater than 0 and at most 1 (1 is solid); "
               f"got {value!r}")
    if isinstance(value, bool | str):
        raise InvalidInputError(problem)
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise InvalidInputError(problem) from None
    if not math.isfinite(number) or not 0 < number <= 1:
        raise InvalidInputError(problem)
    return number


def resolve_text_size(value) -> float:
    """The text factor for a view: the argument, else ``fieldlab.settings.text_size``."""
    if value is not None:
        return text_scale(value)
    from fieldlab import settings

    return text_scale(settings.text_size, where="fieldlab.settings.text_size")


# -- sizes (fractions of the region's largest side) ------------------------------------------------
POINT_CHARGE_RADIUS = 0.015
MIN_POINT_RADIUS_RATIO = 0.4
LABEL_OFFSET = 0.05
FADE_LENGTH = 0.15
FADE_PIECES = 6
PROJECTION_OPACITY = 0.35
FORCE_LENGTH = 0.25
# Arrows at given points (field_vectors(at=...)): the strongest is POINT_ARROW_LENGTH long; the
# others shrink with log10 of their ratio to it, down to POINT_ARROW_MIN_RATIO of that length at
# POINT_ARROW_DECADES decades weaker; their heads stay those of a POINT_ARROW_TIP_LENGTH arrow.
POINT_ARROW_LENGTH = 0.15
POINT_ARROW_MIN_RATIO = 0.25  # a fraction of POINT_ARROW_LENGTH
POINT_ARROW_DECADES = 1.0     # a ratio of |E|, in powers of ten
POINT_ARROW_TIP_LENGTH = 0.08
AXIS_ARROW_GAP = 0.05  # an axis ends at least this far beyond the tip of an arrow at a point
MIN_DISTANCE = 0.01  # d_min: nothing field-dependent is drawn closer to a body than this

TEXT_FONT = "sans-serif"

# -- texts ----------------------------------------------------------------------------------------
ALPHABETS = ("cyrillic", "latin")

TEXTS: dict[str, dict[str, str]] = {
    "cyrillic": {
        "vectors": "Вектори електричног поља (дужина и боја: јачина)",
        "lines": "Линије електричног поља",
        "equipotentials": "Еквипотенцијалне линије",
        "force": "Сила на {name}",
        "point": "Тачка {name}",
        "section": "Пресек {axis} = {value}",
    },
    "latin": {
        "vectors": "Vektori električnog polja (dužina i boja: jačina)",
        "lines": "Linije električnog polja",
        "equipotentials": "Ekvipotencijalne linije",
        "force": "Sila na {name}",
        "point": "Tačka {name}",
        "section": "Presek {axis} = {value}",
    },
}


def resolve_alphabet(value: str | None) -> str:
    """The alphabet for a view: the argument, else ``fieldlab.settings.alphabet``."""
    if value is None:
        from fieldlab import settings

        value = settings.alphabet
    if value not in ALPHABETS:
        where = "alphabet" if value is not None else "fieldlab.settings.alphabet"
        raise InvalidInputError(
            f'{where} must be "cyrillic" (Serbian Cyrillic, the default) or "latin" (Serbian '
            f"Latin); got {value!r}"
        )
    return value


def resolve_theme(value: str | None) -> str:
    """The theme for a view: the argument, else ``fieldlab.settings.theme``."""
    where = "theme"
    if value is None:
        from fieldlab import settings

        value, where = settings.theme, "fieldlab.settings.theme"
    return check_theme(value, where)


def check_theme(value, where: str = "theme") -> str:
    """``value`` if it is a theme's name, else an error that lists them."""
    if not isinstance(value, str) or value not in THEMES:
        raise InvalidInputError(
            f'{where} must be "screen" (light on black, the default) or "print" (dark on white, '
            f"for paper); got {value!r}"
        )
    return value


_PLACEHOLDER = re.compile(r"\{(\w+)\}")


def text_parts(template: str) -> list[tuple[str, str]]:
    """Split a template into ``("text", …)`` and ``("symbol", name)`` parts."""
    parts: list[tuple[str, str]] = []
    pos = 0
    for m in _PLACEHOLDER.finditer(template):
        if m.start() > pos:
            parts.append(("text", template[pos:m.start()]))
        parts.append(("symbol", m.group(1)))
        pos = m.end()
    if pos < len(template):
        parts.append(("text", template[pos:]))
    return parts


# -- colour helpers -------------------------------------------------------------------------------
def _rgb(hex_color: str) -> np.ndarray:
    h = hex_color.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float)


def _hex(rgb) -> str:
    r, g, b = (round(float(c)) for c in np.clip(rgb, 0, 255))
    return f"#{r:02X}{g:02X}{b:02X}"


def ramp(stops, t: float) -> str:
    """Colour at ``t`` ∈ [0, 1] along a list of colour stops (linear in RGB)."""
    t = float(np.clip(t, 0.0, 1.0)) * (len(stops) - 1)
    i = min(math.floor(t), len(stops) - 2)
    f = t - i
    return _hex((1 - f) * _rgb(stops[i]) + f * _rgb(stops[i + 1]))


def charge_color(value: float, scale: float | None = None, palette: Palette | None = None) -> str:
    """Red for positive, blue for negative, grey for zero; with ``scale``, the colour fades
    to grey as ``|value|/scale`` goes to 0 (non-uniform densities). ``palette`` defaults to
    the screen theme."""
    p = SCREEN if palette is None else palette
    if scale is None:
        return p.positive if value > 0 else p.negative if value < 0 else p.neutral
    t = 0.0 if scale == 0 else float(np.clip(value / scale, -1.0, 1.0))
    if t >= 0:
        return ramp((p.neutral, p.positive), t)
    return ramp((p.neutral, p.negative), -t)


def magnitude_color(t: float, palette: Palette | None = None) -> str:
    return ramp((SCREEN if palette is None else palette).magnitude_ramp, t)


# -- numbers --------------------------------------------------------------------------------------
_PREFIXES = {-12: "p", -9: "n", -6: "μ", -3: "m", 0: "", 3: "k", 6: "M", 9: "G"}


def format_si(value: float, unit: str, digits: int = 3) -> str:
    """``1200, "V"`` → ``"1,2 kV"``: an SI prefix, up to ``digits`` significant digits,
    a decimal comma (as in the course)."""
    if value == 0 or not math.isfinite(value):
        return f"0 {unit}" if value == 0 else f"{value} {unit}"
    exp3 = math.floor(math.log10(abs(value)) / 3) * 3
    exp3 = max(min(exp3, 9), -12)
    mantissa = value / 10.0**exp3
    decimals = max(0, digits - 1 - math.floor(math.log10(abs(mantissa))))
    text = f"{mantissa:.{decimals}f}"
    if abs(float(text)) >= 1000 and exp3 < 9:  # rounding carried into the next prefix
        return format_si(float(text) * 10.0**exp3, unit, digits)
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return f"{text.replace('.', ',').replace('-', '−')} {_PREFIXES[exp3]}{unit}"
