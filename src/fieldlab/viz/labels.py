r"""Source and point names, numbers with units, and on-screen texts, as TeX for MathTex.

``Q3`` → ``Q_{3}``, ``Q_ab`` → ``Q_{ab}``, ``Ring1`` → ``\mathrm{Ring}_{1}``. Names are symbols, so
they are always typeset in Latin letters, whatever the alphabet of the surrounding text.
"""

from __future__ import annotations

import re

_SPECIAL = {"\\": r"\backslash{}", "{": r"\{", "}": r"\}", "$": r"\$", "&": r"\&", "#": r"\#",
            "%": r"\%", "^": r"\hat{}", "~": r"\sim{}", "_": r"\_"}
_TRAILING_DIGITS = re.compile(r"^(.*?)(\d+)$")


def escape(text: str) -> str:
    """Escape TeX special characters."""
    return "".join(_SPECIAL.get(c, c) for c in text)


def _base(text: str) -> str:
    text = escape(text)
    if len(text) <= 1 or (text.endswith(("'", "′")) and len(text) == 2):
        return text.replace("′", "'")
    return rf"\mathrm{{{text}}}"


def to_tex(name: str) -> str:
    """A name as a math-mode TeX string, with a subscript for trailing digits or after ``_``."""
    name = str(name)
    if "_" in name.strip("_"):
        base, sub = name.split("_", 1)
        return rf"{_base(base)}_{{{escape(sub)}}}"
    m = _TRAILING_DIGITS.match(name)
    if m and m.group(1):
        return rf"{_base(m.group(1))}_{{{m.group(2)}}}"
    return _base(name)


def si_tex(text: str) -> str:
    r"""A number-with-unit string from :func:`fieldlab.viz.style.format_si` as math-mode TeX:
    the decimal comma as ``{,}``, the unit upright, ``μ`` as ``\mu``."""
    number, _, unit = text.partition(" ")
    number = number.replace(",", "{,}").replace("−", "-")
    unit = unit.replace("μ", r"\mu ")
    return rf"{number}\,\mathrm{{{unit}}}" if unit else number


# -- rich text: words (Pango, any alphabet) and symbols (LaTeX) -----------------------------------
_PLACEHOLDER = re.compile(r"\{(\w+)\}")
_MATH = re.compile(r"\$([^$]+)\$")


def template_parts(template: str, **symbols: str) -> list[tuple[str, str]]:
    """``"Сила на {name}"`` with ``name="Q_{3}"`` → ``[("text", "Сила на "), ("math", "Q_{3}")]``.

    Placeholders take math-mode TeX; the words around them are plain text.
    """
    parts: list[tuple[str, str]] = []
    pos = 0
    for m in _PLACEHOLDER.finditer(template):
        if m.start() > pos:
            parts.append(("text", template[pos:m.start()]))
        parts.append(("math", symbols[m.group(1)]))
        pos = m.end()
    if pos < len(template):
        parts.append(("text", template[pos:]))
    return parts


def title_parts(text: str) -> list[tuple[str, str]]:
    """A user's title: the parts between ``$`` signs are formulas, the rest is text as written."""
    parts: list[tuple[str, str]] = []
    pos = 0
    for m in _MATH.finditer(text):
        if m.start() > pos:
            parts.append(("text", text[pos:m.start()]))
        parts.append(("math", m.group(1)))
        pos = m.end()
    if pos < len(text):
        parts.append(("text", text[pos:]))
    return parts
