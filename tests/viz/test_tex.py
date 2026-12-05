"""The Serbian Latin LaTeX template typesets č ć š ž đ (project-setup spec)."""

import pytest

pytestmark = pytest.mark.viz

LETTERS = "č ć š ž đ Č Ć Š Ž Đ"


def test_serbian_letters_compile(media_dir):
    from manim import Tex

    from fieldlab.viz.tex import serbian_tex_template

    tex = Tex(LETTERS, tex_template=serbian_tex_template())
    # One glyph per letter, so nothing was dropped.
    assert len(tex.family_members_with_points()) == len(LETTERS.split())

