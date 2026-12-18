"""Views on a web page (fieldlab-online design D4, D5): all of it works with Manim blocked."""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from fieldlab import (
    Ball,
    Disc,
    LineSegment,
    NotSupportedError,
    PointCharge,
    SphereSurface,
    Strip,
    System,
)
from fieldlab.coords import x
from fieldlab.viz import online, style

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"


@pytest.fixture
def page(monkeypatch):
    """A connected page: the pictures it received."""
    monkeypatch.setitem(sys.modules, "manim", None)
    got = []
    online.connect(lambda text: got.append(json.loads(text)))
    yield got
    online.connect(None)


def three_charges():
    s = System()
    s.add(PointCharge(20e-12, at=(-0.2, 0, 0), name="Q1"))
    s.add(PointCharge(20e-12, at=(0.2, 0, 0), name="Q2"))
    return s, s.add(PointCharge(-50e-12, at=(0, 0.4, 0), name="Q3"))


def picture(page, view):
    view.window()
    return page[-1]


def of(picture, part, kind=None):
    return [i for i in picture["items"]
            if i["part"] == part and kind in (None, i["type"])]


# -- the connection -------------------------------------------------------------------------------
def test_window_and_show_send_the_view_and_return_nothing(page):
    s, q3 = three_charges()
    view = s.view().field_lines().forces(on=q3)
    assert view.window() is None and view.show() is None
    assert len(page) == 2 and page[0] == page[1]


@pytest.mark.parametrize("call", [lambda v: v.render("slika.mp4"), lambda v: v.scene_class()])
def test_files_and_scenes_point_to_the_guide(page, call):
    with pytest.raises(NotSupportedError, match=r"installed on a computer.*docs/instalacija\.md"):
        call(three_charges()[0].view())
    assert page == []


def test_without_a_page_manim_is_still_needed():
    code = ("import sys; sys.modules['manim'] = None\n"
            "from fieldlab import PointCharge, System\nfrom fieldlab.viz import online\n"
            "s = System(); s.add(PointCharge(1e-9))\n"
            "online.connect(print); s.view(); online.connect(None)\n"
            "try: s.view()\nexcept ImportError as err: print('fieldlab[viz]' in str(err))")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "True"


# -- the description ------------------------------------------------------------------------------
@pytest.mark.parametrize("name", sorted(p.stem for p in EXAMPLES.glob("zadatak_*.py")))
def test_gallery_views_become_valid_json(page, name):
    spec = importlib.util.spec_from_file_location(name, EXAMPLES / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    made = module.make_system()
    view = module.make_view(*(made if isinstance(made, tuple) else (made,)))
    got = picture(page, view)
    assert got["title"]["parts"] and len(got["legend"]["rows"]) == len(view.compute().legend)
    assert {i["part"] for i in got["items"]} == {"axes", "bodies", "layers"}
    assert "NaN" not in json.dumps(got)


def test_positions_are_the_computed_ones(page):
    s, q3 = three_charges()
    view = s.view().field_lines().forces(on=q3)
    got, computed = picture(page, view), view.compute()
    to_scene = computed.region.to_scene
    balls = of(got, "bodies", "ball")
    np.testing.assert_allclose([b["center"] for b in balls],
                               [to_scene(b.primitives[0].position) for b in computed.bodies],
                               atol=1e-4)
    assert [b["color"] for b in balls] == [style.POSITIVE, style.POSITIVE, style.NEGATIVE]
    lines = of(got, "layers", "lines")[0]
    assert len(lines["paths"]) == len(computed.layers[0].lines)
    np.testing.assert_allclose(np.reshape(lines["paths"][0], (-1, 3)),
                               to_scene(computed.layers[0].lines[0]), atol=1e-4)
    assert lines["opacity"] == style.FIELD_OPACITY and lines["color"] == style.LINE_COLOR


def test_a_force_arrow_ends_at_the_tip_of_its_head(page):
    s, q3 = three_charges()
    view = s.view().forces(on=q3, width="thick", opacity=0.5)
    got, arrow = picture(page, view), view.compute().layers[0].arrows[0]
    shaft, head = of(got, "layers", "lines")[0], of(got, "layers", "triangles")[0]
    tip = view.compute().region.to_scene(arrow.start + arrow.vector)
    corners = np.reshape(head["points"], (-1, 3))
    np.testing.assert_allclose(corners[0], tip, atol=1e-4)
    assert len(corners) == 6                                    # two crossed heads in 3D
    assert np.linalg.norm(np.array(shaft["paths"][0][3:]) - tip) == pytest.approx(
        style.FORCE_TIP * 1.6, abs=1e-3)
    assert shaft["width"] == pytest.approx(style.WIDTHS["forces"] * 1.6)
    assert shaft["opacity"] == head["opacity"] == 0.5


def test_components_are_dashed(page):
    s = System()
    s.add(PointCharge(1e-9, at=(0.1, 0.2, 0)))
    q = s.add(PointCharge(1e-9, at=(0, 0, 0)))
    got = picture(page, s.view(cross_section="z=0").forces(on=q, components=True))
    dashes = [i for i in of(got, "layers", "lines") if len(i["paths"]) > 1]
    assert len(dashes) == 2


def test_zero_force_and_values_have_labels(page):
    s = System()
    s.add(PointCharge(1e-9, at=(-0.1, 0, 0)))
    middle = s.add(PointCharge(1e-9, at=(0, 0, 0)))
    s.add(PointCharge(1e-9, at=(0.1, 0, 0)))
    view = s.view(cross_section="z=0").forces(on=middle).equipotentials(labels=True)
    labels = picture(page, view)["labels"]
    assert [la["tex"] for la in labels if la["role"] == "force"] == ["F = 0"]
    values = [la for la in labels if la["role"] == "value"]
    assert len(values) == len(view.compute().layers[1].labels)
    assert all(la["level"] >= 0 for la in values)


def test_a_point_with_a_vector_offers_places_for_its_label(page):
    s, _ = three_charges()
    P = (0.1, 0.1, 0)
    got = picture(page, s.view(cross_section="z=0").point(P, "P").field_vectors(at=[P]))
    (label,) = [la for la in got["labels"] if la["role"] == "point"]
    assert len(label["places"]) == 4 and len(label["arrows"]) == 1
    assert label["arrows"][0][0] == label["from"]


@pytest.mark.parametrize("source, kinds, cut", [
    (PointCharge(1e-9, at=(0, 0, 0)), {"ball"}, {"disc"}),
    (LineSegment((-0.1, 0, 0), (0.1, 0, 0), Q=1e-9), {"lines"}, {"lines"}),
    (LineSegment((-0.1, 0, 0), (0.1, 0, 0), Q_prime=1e-9 * x), {"lines"}, {"lines"}),
    (Disc(0.1, Q=1e-9), {"triangles"}, {"triangles"}),
    (SphereSurface(0.1, Q=1e-9), {"triangles"}, {"lines"}),
    (Strip(1e-9, x=(-0.1, 0.1), y=0), {"triangles"}, {"lines"}),
    (Ball(0.1, Q=1e-9), {"ball"}, {"disc"}),
])
def test_every_kind_of_body(page, source, kinds, cut):
    for section, expected in ((None, kinds), ("z=0", cut)):
        s = System()
        s.add(source)
        got = picture(page, s.view(cross_section=section))
        assert got["mode"] == ("3d" if section is None else "plane")
        assert {i["type"] for i in of(got, "bodies")} == expected


def test_a_density_that_varies_colours_each_piece(page):
    s = System()
    s.add(LineSegment((-0.1, 0, 0), (0.1, 0, 0), Q_prime=1e-9 * x))
    (line,) = of(picture(page, s.view()), "bodies", "lines")
    assert len(line["colors"]) == len(line["paths"])
    blue, red = (int(line["colors"][i][5:7], 16) > int(line["colors"][i][1:3], 16)
                 for i in (0, -1))
    assert blue and not red


def test_a_body_outside_the_plane_is_faded(page):
    s = System()
    s.add(PointCharge(1e-9, at=(0, 0, 0.1), name="Q1"))
    s.add(PointCharge(1e-9, at=(0.2, 0, 0), name="Q2"))
    got = picture(page, s.view(cross_section="z=0"))
    assert [i["opacity"] for i in of(got, "bodies")] == [style.PROJECTION_OPACITY, 1]
    assert [la["opacity"] for la in got["labels"] if la["role"] == "name"] == [
        style.PROJECTION_OPACITY, 1]


def test_switches_are_reported_and_everything_is_sent(page):
    s, _ = three_charges()
    view = s.view(axes=False, legend=False, labels=False, show_title=False).field_lines()
    view.title("Три тела")
    got = picture(page, view)
    assert got["shown"] == {"axes": False, "legend": False, "names": False, "title": False}
    assert of(got, "axes") and got["legend"]["rows"] and got["title"]["parts"]
    assert {"name", "tick", "axis"} <= {la["role"] for la in got["labels"]}
    assert not view.axes and not view.legend and not view.labels and not view.show_title


def test_theme_alphabet_and_text_size(page):
    s, _ = three_charges()
    plain = picture(page, s.view().field_lines())
    got = picture(page, s.view(theme="print", alphabet="latin", text_size=2).field_lines())
    assert (plain["background"], got["background"]) == ("#000000", "#FFFFFF")
    assert plain["legend"]["rows"][0]["parts"] == [["text", "Линије електричног поља"]]
    assert got["legend"]["rows"][0]["parts"] == [["text", "Linije električnog polja"]]
    assert got["legend"]["size"] == pytest.approx(2 * plain["legend"]["size"], abs=1e-4)
    assert of(got, "layers", "lines")[0]["color"] == style.PRINT.lines
