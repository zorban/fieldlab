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
    assert all(ext in str(err.value) for ext in (".mp4", ".gif", ".png"))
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
    ipython = types.ModuleType("IPython")
    ipython.get_ipython = lambda: types.SimpleNamespace(kernel=object())
    ipython.display = display_mod
    monkeypatch.setitem(sys.modules, "IPython", ipython)
    monkeypatch.setitem(sys.modules, "IPython.display", display_mod)
    monkeypatch.setattr(view_module, "_in_jupyter", REAL_IN_JUPYTER)

    s, _ = problem_4()
    path = s.view().show()          # open=True, but in Jupyter nothing is opened
    assert calls == [("image", str(path))]
