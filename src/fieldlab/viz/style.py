"""Colours, sizes, colour ramps, on-screen texts in both alphabets, SI number formatting
(design D10, D13). Nothing here imports manim.
"""

from __future__ import annotations

import math
import re

import numpy as np

from fieldlab.errors import InvalidInputError

# -- colours --------------------------------------------------------------------------------------
POSITIVE = "#E53935"
NEGATIVE = "#1E88E5"
NEUTRAL = "#9E9E9E"
AXES_COLOR = "#BDBDBD"
LINE_COLOR = "#FFD54F"
EQUIPOTENTIAL_COLOR = "#4DD0E1"
FORCE_COLOR = "#FF9800"
POINT_COLOR = "#FFFFFF"
TEXT_COLOR = "#FFFFFF"
#: Field strength ramp, weak → strong (violet → yellow; light enough on a black background).
MAGNITUDE_RAMP = ("#7B5EA7", "#3B7DD8", "#21A68C", "#8CD150", "#FDE725")

# -- sizes (fractions of the region's largest side) ------------------------------------------------
POINT_CHARGE_RADIUS = 0.03
MIN_POINT_RADIUS_RATIO = 0.4
LABEL_OFFSET = 0.05
FADE_LENGTH = 0.15
FADE_PIECES = 6
PROJECTION_OPACITY = 0.35
FORCE_LENGTH = 0.25
EXPLICIT_CELL = 0.10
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


def charge_color(value: float, scale: float | None = None) -> str:
    """Red for positive, blue for negative, grey for zero; with ``scale``, the colour fades
    to grey as ``|value|/scale`` goes to 0 (non-uniform densities)."""
    if scale is None:
        return POSITIVE if value > 0 else NEGATIVE if value < 0 else NEUTRAL
    t = 0.0 if scale == 0 else float(np.clip(value / scale, -1.0, 1.0))
    if t >= 0:
        return ramp((NEUTRAL, POSITIVE), t)
    return ramp((NEUTRAL, NEGATIVE), -t)


def magnitude_color(t: float) -> str:
    return ramp(MAGNITUDE_RAMP, t)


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
