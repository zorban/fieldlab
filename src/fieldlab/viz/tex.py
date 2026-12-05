r"""LaTeX template for on-screen labels in Serbian Latin.

Manim's default template uses the OT1 font encoding, which cannot typeset č, ć, š, ž and đ
(đ in particular has no OT1 glyph). This template adds ``\usepackage[T1]{fontenc}`` and
``lmodern`` so all five letters, upper and lower case, render in text and math labels.
"""

from __future__ import annotations

from functools import cache

from fieldlab.viz import require_manim

PREAMBLE = r"""
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
"""


@cache
def serbian_tex_template():
    """Return a Manim ``TexTemplate`` that typesets Serbian Latin letters."""
    manim = require_manim()
    template = manim.TexTemplate()
    template.add_to_preamble(PREAMBLE)
    return template
