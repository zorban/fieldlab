"""Text size in the scene (sizes-and-opacity design D6): every text scales together, names stay
beside their bodies, and the title and legend stay inside the frame."""

import json

import numpy as np
import pytest

from tests.viz.test_cairo_unchanged import (
    BASELINE,
    _hash,
    dipole_section,
    environment,
    problem_4_3d,
)
from tests.viz.test_look import build

pytestmark = pytest.mark.viz
CASES = {"problem_4_3d": problem_4_3d, "dipole_section": dipole_section}


def test_explicit_medium_is_the_baseline(tmp_path, monkeypatch):
    from fieldlab.viz import view as view_module

    if not BASELINE.exists():
        pytest.skip("no Cairo baseline recorded")
    recorded = json.loads(BASELINE.read_text())
    if recorded["environment"] != environment():
        pytest.skip("Cairo baseline was recorded in another environment")
    monkeypatch.setattr(view_module, "_in_jupyter", lambda: False)
    hashes = {name: _hash(lambda make=make: make(text_size="medium"), tmp_path, monkeypatch)
              for name, make in CASES.items()}
    assert hashes == recorded["sha256"]


def _texts(scene):
    """Every MathTex and MarkupText in the scene, by part."""
    import manim

    parts = scene.fieldlab_parts
    groups = {"names": parts["names"], "ticks": parts["ticks"],
              "axis_labels": parts["axis_labels"], "title": [parts["title"]],
              "legend": [parts["legend"]],
              "layer_labels": [lab for _, labs in parts["layers"] for lab in labs]}
    out = {}
    for key, mobs in groups.items():
        sizes = set()
        for mob in mobs:
            if mob is None:
                continue
            for sub in mob.get_family():
                if isinstance(sub, manim.MathTex | manim.MarkupText):
                    sizes.add(round(sub.font_size, 3))
        out[key] = sizes
    return out


@pytest.mark.parametrize("case", ["problem_4_3d", "dipole_section"])
@pytest.mark.parametrize(("size", "factor"), [("large", 1.25), (2, 2.0)])
def test_every_text_scales_by_the_factor(tmp_path, case, size, factor):
    """Also when the plot is made smaller to clear the legend (labels keep their size)."""
    medium = build(CASES[case](text_size="medium").title("Сила на $Q_3$"), tmp_path, _texts)
    larger = build(CASES[case](text_size=size).title("Сила на $Q_3$"), tmp_path, _texts)
    assert set(medium) == set(larger)
    for key, sizes in medium.items():
        assert sizes, key
        assert larger[key] == {round(factor * size, 3) for size in sizes}, key


def _names_clear_of_bodies(scene):
    parts = scene.fieldlab_parts
    bodies, names = list(parts["bodies"]), parts["body_labels"]
    assert len(bodies) == len(names) >= 2
    for body, name in zip(bodies, names, strict=True):
        radius = max(body.width, body.height) / 2
        distance = np.linalg.norm(name.get_center() - body.get_center())
        # no corner of the name over the body (without the outward move this fails from 2 on)
        assert distance >= radius + np.hypot(name.width, name.height) / 2


@pytest.mark.parametrize("case", ["problem_4_3d", "dipole_section"])
@pytest.mark.parametrize("size", ["medium", "large", 2, 3])
def test_names_stay_beside_their_bodies(tmp_path, case, size):
    build(CASES[case](text_size=size), tmp_path, _names_clear_of_bodies)


@pytest.mark.parametrize("case", ["problem_4_3d", "dipole_section"])
def test_title_and_legend_inside_the_frame_at_3(tmp_path, case):
    import manim

    def check(scene):
        half_w, half_h = manim.config.frame_width / 2, manim.config.frame_height / 2
        parts = scene.fieldlab_parts
        title, legend = parts["title"], parts["legend"]
        for mob in (title, legend):
            assert mob is not None
            assert -half_w <= mob.get_left()[0] and mob.get_right()[0] <= half_w
            assert -half_h <= mob.get_bottom()[1] and mob.get_top()[1] <= half_h
        assert legend.get_top()[1] < title.get_bottom()[1]

    view = CASES[case](text_size=3).title("Задатак 4: сила на $Q_3$ — ђ ћ љ њ џ ј")
    build(view, tmp_path, check)


def _plot_box(scene):
    """The screen box of the axes, bodies and labels, from Cairo's own camera."""
    camera = scene.renderer.camera
    parts = scene.fieldlab_parts
    points = np.vstack([mob.get_all_points() for mob in (parts["axes"], parts["bodies"])
                        if len(mob.get_all_points())])
    xy = camera.project_points(points)[:, :2]
    boxes = [(*xy.min(axis=0), *xy.max(axis=0))]
    labels = [*parts["axis_labels"], *parts["ticks"], *parts["body_labels"],
              *(lab for _, labs in parts["layers"] for lab in labs)]
    for lab in labels:
        x, y = camera.project_point(lab.get_center())[:2]
        boxes.append((x - lab.width / 2, y - lab.height / 2, x + lab.width / 2,
                      y + lab.height / 2))
    b = np.array(boxes)
    return b[:, 0].min(), b[:, 1].min(), b[:, 2].max(), b[:, 3].max()


def _clear(box, mob):
    left, bottom, right, top = box
    return (right <= mob.get_left()[0] or mob.get_right()[0] <= left
            or top <= mob.get_bottom()[1] or mob.get_top()[1] <= bottom)


@pytest.mark.parametrize("size", ["large", 2, 3])
def test_3d_plot_is_kept_clear_of_title_and_legend(tmp_path, size):
    """design D6: in 3D the axes, bodies and labels stay clear of the overlay (field lines may
    pass under it); the plot is made smaller and moved, the text keeps its size."""
    def check(scene):
        parts = scene.fieldlab_parts
        box = _plot_box(scene)
        assert _clear(box, parts["legend"]) and _clear(box, parts["title"])

    build(problem_4_3d(text_size=size).title("Задатак 4: сила на $Q_3$"), tmp_path, check)


def test_3d_plot_is_not_moved_when_nothing_overlaps(tmp_path):
    """At the medium size nothing overlaps book problem 4's legend: the plot stays as drawn
    without a legend."""
    def axes_box(scene):
        return _plot_box(scene)

    with_legend = build(problem_4_3d(), tmp_path, axes_box)
    without = build(problem_4_3d(legend=False), tmp_path, axes_box)
    assert np.allclose(with_legend, without)


# -- line width and opacity of a layer (design D6, task 4.2) --------------------------------------
def _look(width, opacity, default):
    return {"width": width, "opacity": default if opacity is None else opacity}


def problem_4_look(width="normal", opacity=None, **options):
    """``problem_4_3d`` with every layer's width and opacity given (``None``: each layer's
    default, written out)."""
    from fieldlab import PointCharge, System
    from fieldlab.units import pC
    from fieldlab.viz.style import FIELD_OPACITY
    from tests.viz.test_cairo_unchanged import A

    s = System()
    s.add(PointCharge(20 * pC, at=(-A, 0, 0), name="Q1"))
    s.add(PointCharge(20 * pC, at=(A, 0, 0), name="Q2"))
    q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * A, 0), name="Q3"))
    return (s.view(**options).field_lines(**_look(width, opacity, FIELD_OPACITY))
            .forces(on=q3, components=True, **_look(width, opacity, 1.0))
            .point((0, A, 0), "A", opacity=_look(width, opacity, 1.0)["opacity"]))


def dipole_look(width="normal", opacity=None, **options):
    """``dipole_section`` with every layer's width and opacity given (``None``: each layer's
    default, written out)."""
    from fieldlab import PointCharge, System
    from fieldlab.units import cm, nC
    from fieldlab.viz.style import FIELD_OPACITY

    s = System()
    s.add(PointCharge(1 * nC, at=(-5 * cm, 0, 0), name="Q1"))
    s.add(PointCharge(-1 * nC, at=(5 * cm, 0, 0), name="Q2"))
    return (s.view(cross_section="z=0", **options)
            .field_lines(**_look(width, opacity, FIELD_OPACITY))
            .equipotentials(labels=True, **_look(width, opacity, FIELD_OPACITY))
            .field_vectors(**_look(width, opacity, 1.0)))


LOOKS = {"problem_4_3d": problem_4_look, "dipole_section": dipole_look}


def test_explicit_default_looks_are_the_baseline(tmp_path, monkeypatch):
    from fieldlab.viz import view as view_module

    if not BASELINE.exists():
        pytest.skip("no Cairo baseline recorded")
    recorded = json.loads(BASELINE.read_text())
    if recorded["environment"] != environment():
        pytest.skip("Cairo baseline was recorded in another environment")
    monkeypatch.setattr(view_module, "_in_jupyter", lambda: False)
    hashes = {name: _hash(lambda make=make: make(width="normal"), tmp_path, monkeypatch)
              for name, make in LOOKS.items()}
    assert hashes == recorded["sha256"]


def _strokes(mob):
    """The stroke widths of a mobject's drawn parts that have a stroke, in family order."""
    return [sub.get_stroke_width() for sub in mob.family_members_with_points()
            if sub.get_stroke_width() > 0]


def _triangles(group):
    import manim

    return [sub for sub in group.get_family() if type(sub) is manim.Polygon]


def _looks(scene):
    import manim

    out = []
    for (group, _), layer in zip(scene.fieldlab_parts["layers"], scene.fieldlab_view.layers,
                                 strict=True):
        arrows = [a for a in group if isinstance(a, manim.Arrow)]
        out.append({
            "kind": layer.kind,
            "strokes": [w for child in group for w in _strokes(child)],
            "triangles": [np.linalg.norm(t.get_vertices()[0] - t.get_vertices()[1])
                          for t in _triangles(group)],
            "tips": [a.get_tip().length for a in arrows],
            "arrows": [a.get_length() for a in arrows],
        })
    rows = scene.fieldlab_parts["legend"]
    swatches = [row[0] for row in rows]
    return out, [s.get_stroke_width() for s in swatches if isinstance(s, manim.Line)]


@pytest.mark.parametrize("case", ["problem_4_3d", "dipole_section"])
def test_thick_layers_have_1_6_times_the_widths(tmp_path, case):
    normal, normal_swatches = build(LOOKS[case](), tmp_path, _looks)
    thick, thick_swatches = build(LOOKS[case](width="thick"), tmp_path, _looks)
    for a, b in zip(normal, thick, strict=True):
        if a["kind"] == "point":        # a point has no width, only an opacity
            assert a == b
            continue
        assert a["strokes"] and len(a["strokes"]) == len(b["strokes"]), a["kind"]
        assert np.allclose(np.array(b["strokes"]) / a["strokes"], 1.6), a["kind"]
        assert np.allclose(np.array(b["triangles"]) / a["triangles"], 1.6), a["kind"]
        # arrow tips grow too, but stay at most half the arrow (field vectors reach that cap)
        expected = np.minimum(1.6 * np.array(a["tips"]), 0.5 * np.array(a["arrows"]))
        assert np.allclose(b["tips"], expected, rtol=1e-3), a["kind"]
    assert np.allclose(np.array(thick_swatches) / normal_swatches, 1.6)
    kinds = {layer["kind"] for layer in normal if layer["triangles"]}
    assert kinds == ({"lines", "forces"} if case == "problem_4_3d" else {"lines"})


def _opacities(scene):
    """Every opacity drawn by the layers: strokes, fills of arrowheads and dots, labels (fill
    and their Cairo outline) and the legend swatches."""
    import manim

    parts = scene.fieldlab_parts
    seen = []
    for group, labels in parts["layers"]:
        for sub in group.family_members_with_points():
            if sub.get_stroke_width() > 0:
                seen.append(("stroke", type(sub).__name__, sub.get_stroke_opacity()))
            if isinstance(sub, manim.Polygon | manim.Dot | manim.ArrowTip):
                seen.append(("fill", type(sub).__name__, sub.get_fill_opacity()))
        for label in labels:
            for sub in label.family_members_with_points():
                seen.append(("label", "fill", sub.get_fill_opacity()))
                seen.append(("label", "outline", sub.background_stroke_rgbas[0, 3]))
    for row in parts["legend"]:
        swatch = row[0]
        attr = (swatch.get_fill_opacity() if isinstance(swatch, manim.Dot)
                else swatch.get_stroke_opacity())
        seen.append(("swatch", type(swatch).__name__, attr))
    return seen


@pytest.mark.parametrize("case", ["problem_4_3d", "dipole_section"])
def test_half_transparent_layers(tmp_path, case):
    seen = build(LOOKS[case](opacity=0.5), tmp_path, _opacities)
    kinds = {(what, name) for what, name, _ in seen}
    assert ("label", "outline") in kinds and any(what == "swatch" for what, _ in kinds)
    assert any(what == "fill" for what, _ in kinds)
    for what, name, opacity in seen:
        assert opacity == pytest.approx(0.5), (what, name)


def test_faded_point_multiplies_the_opacities(tmp_path):
    from fieldlab import PointCharge, System
    from fieldlab.units import nC
    from fieldlab.viz import style

    s = System()
    s.add(PointCharge(1 * nC, name="Q"))
    view = s.view(cross_section="z=0").point((0.05, 0, 0.02), "A", opacity=0.5)

    def check(scene):
        (group, labels), = scene.fieldlab_parts["layers"]
        dot, = group
        assert dot.get_fill_opacity() == pytest.approx(0.5 * style.PROJECTION_OPACITY)
        for sub in labels[0].family_members_with_points():
            assert sub.get_fill_opacity() == pytest.approx(0.5 * style.PROJECTION_OPACITY)
        swatch = scene.fieldlab_parts["legend"][0][0]
        assert swatch.get_fill_opacity() == pytest.approx(0.5)

    build(view, tmp_path, check)


@pytest.mark.parametrize("case", ["problem_4_3d", "dipole_section"])
@pytest.mark.parametrize("opacity", [1.0, 0.4])
def test_no_polyline_is_filled(tmp_path, case, opacity):
    """design D6: an opacity must not fill an open curve (field lines, equipotentials, dashes)."""
    import manim

    def check(scene):
        count = 0
        for group, _ in scene.fieldlab_parts["layers"]:
            for sub in group.get_family():
                # our polylines, dashed lines and their dashes (arrows are filled shafts with
                # no area, as before; arrowheads are meant to be filled)
                if type(sub) in (manim.VMobject, manim.DashedLine, manim.Line):
                    count += 1
                    assert sub.get_fill_opacity() == 0, type(sub).__name__
        assert count > 0

    build(LOOKS[case](width="thin", opacity=opacity), tmp_path, check)


def test_thick_force_label_clears_the_wider_tip(tmp_path):
    """Found in the width review (task 4.4): a thick arrow's tip is wider, so its label moves out
    along the arrow by the extra half width (0.6 × 0.3 / 2 scene units at "thick")."""
    import manim

    def gap(scene):
        for layer, (group, labels) in zip(scene.fieldlab_view.layers,
                                          scene.fieldlab_parts["layers"], strict=True):
            if layer.kind == "forces":
                arrow, = (a for a in group if isinstance(a, manim.Arrow))
                return np.linalg.norm(labels[0].get_center() - arrow.get_end())
        raise AssertionError("no forces layer")

    normal = build(problem_4_look(), tmp_path, gap)
    thick = build(problem_4_look(width="thick"), tmp_path, gap)
    thin = build(problem_4_look(width="thin"), tmp_path, gap)
    assert thick - normal == pytest.approx(0.6 * 0.3 / 2, abs=1e-6)
    assert thin == pytest.approx(normal)


def test_a_quiet_field_by_default(tmp_path):
    """Scenario "A quiet field by default" (user's review, task 4.6): field lines and
    equipotentials at 0.7, the force solid."""
    from fieldlab import PointCharge, System
    from fieldlab.units import pC
    from tests.viz.test_cairo_unchanged import A

    s = System()
    s.add(PointCharge(20 * pC, at=(-A, 0, 0), name="Q1"))
    s.add(PointCharge(20 * pC, at=(A, 0, 0), name="Q2"))
    q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * A, 0), name="Q3"))
    view = s.view().field_lines().equipotentials().forces(on=q3)

    def check(scene):
        out = {}
        for layer, (group, labels) in zip(scene.fieldlab_view.layers,
                                          scene.fieldlab_parts["layers"], strict=True):
            strokes = {round(sub.get_stroke_opacity(), 6)
                       for sub in group.family_members_with_points()
                       if sub.get_stroke_width() > 0}
            labels = {round(sub.get_fill_opacity(), 6) for lab in labels
                      for sub in lab.family_members_with_points()}
            out[layer.kind] = (strokes, labels)
        return out

    seen = build(view, tmp_path, check)
    assert seen["lines"][0] == {0.7}
    assert seen["equipotentials"][0] == {0.7}
    assert seen["forces"] == ({1.0}, {1.0})
