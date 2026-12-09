"""Preview, render, scene_class and Jupyter display (system-view spec "Preview and render";
design D12). Every test runs in a temporary directory."""

import sys
import types

import numpy as np
import pytest

from fieldlab import InvalidInputError, PointCharge, Strip, System
from fieldlab.units import m, nC, pC
from fieldlab.viz import view as view_module

pytestmark = pytest.mark.viz
A = 0.2 * m
REAL_IN_JUPYTER = view_module._in_jupyter


def problem_4():
    s = System()
    s.add(PointCharge(20 * pC, at=(-A, 0, 0), name="Q1"))
    s.add(PointCharge(20 * pC, at=(A, 0, 0), name="Q2"))
    q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * A, 0), name="Q3"))
    return s, q3


@pytest.fixture(autouse=True)
def in_tmp(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(view_module, "_in_jupyter", lambda: False)
    return tmp_path


def _is_png(path):
    return path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_show_problem_4_in_3d(in_tmp):
    s, q3 = problem_4()
    v = s.view()
    v.field_lines().forces(on=q3, components=True).point((0, A, 0), "A")
    path = v.show(open=False)
    assert path.is_absolute() and path.is_relative_to(in_tmp / "media")
    assert _is_png(path)


def test_show_strip_cross_section_opens_the_image(in_tmp, monkeypatch):
    import manim.utils.file_ops as file_ops

    opened = []
    monkeypatch.setattr(file_ops, "open_file", opened.append)
    s = System()
    s.add(Strip(2 * nC / m**2, x=(-0.1, 0.1), y=0, name="S"))
    s.add(PointCharge(-1 * nC, at=(0, 0.1, 0), name="Q"))
    v = s.view(cross_section="z=0")
    v.field_lines().equipotentials().field_vectors()
    path = v.show()
    assert _is_png(path)
    assert opened == [path]


def test_render_formats_overwrite_and_absolute_path(in_tmp):
    s, q3 = problem_4()
    before = np.asarray(s.force_on(q3).value, dtype=float)
    v = s.view(cross_section="z=0")
    v.field_lines(count=6).forces(on=q3)

    (in_tmp / "out").mkdir()
    old = in_tmp / "out" / "slika.png"
    old.write_bytes(b"old file")
    png = v.render("out/slika.png", quality="low")
    assert png == old.resolve() and png.is_absolute()
    assert _is_png(png)

    gif = v.render("film.gif", quality="low")
    assert gif.read_bytes()[:6] in (b"GIF87a", b"GIF89a")

    mp4 = v.render("film.mp4", quality="low")
    assert mp4.stat().st_size > 1000 and mp4.read_bytes()[4:8] == b"ftyp"

    after = np.asarray(s.force_on(q3).value, dtype=float)
    assert np.array_equal(before, after)


def test_bad_suffix_and_quality_fail_before_rendering(monkeypatch):
    s, _ = problem_4()
    v = s.view()

    def no_render(*args, **kwargs):
        raise AssertionError("rendering started")

    monkeypatch.setattr(view_module.View, "_render_file", no_render)
    with pytest.raises(InvalidInputError) as err:
        v.render("film.avi")
    assert all(ext in str(err.value) for ext in (".mp4", ".gif", ".png", ".svg"))
    with pytest.raises(InvalidInputError) as err:
        v.render("film.mp4", quality="ultra")
    assert all(q in str(err.value) for q in ('"low"', '"medium"', '"high"'))


def test_scene_class_can_be_extended(in_tmp):
    import manim

    s, q3 = problem_4()
    v = s.view(cross_section="z=0")
    v.forces(on=q3)
    base = v.scene_class()

    class MyScene(base):
        def construct(self):
            super().construct()
            self.play(manim.Write(manim.Text("крај").to_edge(manim.DOWN)), run_time=0.3)

    MyScene.animate_layers = False
    with manim.tempconfig({"media_dir": str(in_tmp / "media"), "quality": "low_quality",
                           "disable_caching": True, "verbosity": "WARNING",
                           "progress_bar": "none"}):
        scene = MyScene()
        scene.render()
        movie = scene.renderer.file_writer.movie_file_path
    assert movie is not None and movie.exists()
    assert scene.fieldlab_view.layers[0].kind == "forces"


def test_jupyter_displays_the_image_once(in_tmp, monkeypatch):
    # a stub IPython whose shell has a kernel, as in Jupyter; the real detection is used
    calls = []
    display_mod = types.ModuleType("IPython.display")
    display_mod.display = calls.append
    display_mod.Image = lambda filename: ("image", filename)
    display_mod.Video = lambda path, embed: ("video", path)
    display_mod.SVG = lambda filename: ("svg", filename)
    ipython = types.ModuleType("IPython")
    ipython.get_ipython = lambda: types.SimpleNamespace(kernel=object())
    ipython.display = display_mod
    monkeypatch.setitem(sys.modules, "IPython", ipython)
    monkeypatch.setitem(sys.modules, "IPython.display", display_mod)
    monkeypatch.setattr(view_module, "_in_jupyter", REAL_IN_JUPYTER)

    s, _ = problem_4()
    path = s.view().show()          # open=True, but in Jupyter nothing is opened
    assert calls == [("image", str(path))]
    svg = s.view().render("slika.svg", quality="low")
    assert calls[1:] == [("svg", str(svg))]                         # an SVG once, as SVG


# -- SVG (svg-and-print-theme) --------------------------------------------------------------------
def test_render_svg(in_tmp):
    import re

    s, q3 = problem_4()
    before = np.asarray(s.force_on(q3).value, dtype=float)
    v = s.view()
    v.field_lines(count=6).forces(on=q3)
    (in_tmp / "out").mkdir()
    old = in_tmp / "out" / "slika.svg"
    old.write_text("old file")
    svg = v.render("out/slika.svg", quality="low")
    assert svg == old.resolve() and svg.is_absolute()
    text = svg.read_text()
    assert text.startswith("<?xml") and "<svg" in text[:300]
    assert re.search(r'width="854(pt)?" height="480(pt)?"', text[:400])
    assert text.count("<path") > 50 and "<image" not in text
    assert 'fill="rgb(0%, 0%, 0%)"' in text   # black screen paper
    high = v.render("high.svg", quality="high")
    assert re.search(r'width="1920(pt)?" height="1080(pt)?"', high.read_text()[:400])
    after = np.asarray(s.force_on(q3).value, dtype=float)
    assert np.array_equal(before, after)


def test_print_svg_is_transparent(in_tmp):
    """The page is the paper: a print SVG has no background rectangle to cover it or to be
    clicked on in an editor; a screen SVG keeps its black."""
    s, _ = problem_4()
    v = s.view(theme="print").field_lines(count=6)
    text = v.render("print.svg", quality="low").read_text()
    assert "<rect" not in text
    assert "<path" in text
    v.theme = "screen"
    text = v.render("screen.svg", quality="low").read_text()
    first_rect = text[text.index("<rect"):text.index("/>", text.index("<rect"))]
    assert "0%, 0%, 0%" in first_rect


def _rasterise(svg, width, height):
    cairosvg = pytest.importorskip("cairosvg")
    from io import BytesIO

    from PIL import Image

    png = cairosvg.svg2png(url=str(svg), output_width=width, output_height=height,
                           background_color="white")  # the paper under a transparent print SVG
    return np.asarray(Image.open(BytesIO(png)).convert("RGB"), dtype=float)


def _section():
    s = System()
    s.add(PointCharge(1 * nC, at=(-0.05, 0, 0), name="Q1"))
    s.add(PointCharge(-1 * nC, at=(0.05, 0, 0), name="Q2"))
    return s.view(cross_section="z=0").field_lines().equipotentials(labels=True)


@pytest.mark.slow
@pytest.mark.parametrize("theme", ["screen", "print"])
@pytest.mark.parametrize("kind", ["3d", "section"])
def test_svg_is_the_png_picture(in_tmp, kind, theme):
    """system-view scenarios "Vector image for an exam" and "A cross-section as SVG"."""
    from PIL import Image

    if kind == "3d":
        s, q3 = problem_4()
        v = s.view().field_lines().forces(on=q3)
    else:
        v = _section()
    v.theme = theme
    png = np.asarray(Image.open(v.render("a.png", quality="medium")).convert("RGB"),
                     dtype=float)
    svg = _rasterise(v.render("a.svg", quality="medium"), png.shape[1], png.shape[0])
    assert svg.shape == png.shape
    # the same picture: anti-aliasing differs a little along edges, nothing else
    assert np.abs(svg - png).mean() < 2.0
    assert (np.abs(svg - png).max(axis=2) > 60).mean() < 0.01
    # red stays red (Manim's red/blue swap is undone): where the PNG is clearly red, so is the SVG
    red = (png[..., 0] > 180) & (png[..., 2] < 100)
    assert red.sum() > 20
    assert (svg[red][:, 0] > svg[red][:, 2] + 60).mean() > 0.9
