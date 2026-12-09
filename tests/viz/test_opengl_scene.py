"""The scene builder under Manim's OpenGL renderer, rendered off-screen (interactive-window design
D1). The window itself is tested in test_window.py."""

import numpy as np
import pytest

from fieldlab import PointCharge, System
from fieldlab.units import cm, m, nC, pC

pytestmark = [pytest.mark.viz, pytest.mark.opengl]
A = 0.2 * m


def problem_4(**options):
    s = System()
    s.add(PointCharge(20 * pC, at=(-A, 0, 0), name="Q1"))
    s.add(PointCharge(20 * pC, at=(A, 0, 0), name="Q2"))
    q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * A, 0), name="Q3"))
    return s.view(**options).field_lines().forces(on=q3, components=True).point((0, A, 0), "A")


def dipole_section(**options):
    s = System()
    s.add(PointCharge(1 * nC, at=(-5 * cm, 0, 0), name="Q1"))
    s.add(PointCharge(-1 * nC, at=(5 * cm, 0, 0), name="Q2"))
    return (s.view(cross_section="z=0", **options).title("Дипол")
            .field_lines().equipotentials(labels=True))


def render_opengl(view, tmp_path, check=None):
    """Build the view's scene under OpenGL without a window and return its RGB frame.

    ``check(scene)`` runs while the OpenGL configuration is active: Manim switches its classes
    with the configuration, so OpenGL mobjects cannot be inspected after it ends.
    """
    import manim

    cls = view.scene_class()
    cls.animate_layers = False
    with manim.tempconfig({"renderer": "opengl", "format": "png", "quality": "medium_quality",
                           "media_dir": str(tmp_path / "media"), "verbosity": "ERROR",
                           "disable_caching": True, "progress_bar": "none"}):
        scene = cls()
        scene.render()
        frame = scene.renderer.get_frame()[..., :3].copy()
        try:
            if check is not None:
                check(scene)
        finally:
            # Manim never releases its context; several left at exit end the process with an
            # X error
            scene.renderer.context.release()
    return frame


def _bright(frame):
    return int((frame.max(axis=2) > 140).sum())


@pytest.mark.parametrize("make", [problem_4, dipole_section], ids=["3d", "section"])
def test_builds_with_names_ticks_and_overlay(make, tmp_path):
    three_d = make is problem_4
    frame = render_opengl(make(), tmp_path, lambda scene: _check_parts(scene, three_d))
    assert _bright(frame) > 0


def _check_parts(scene, three_d):
    parts = scene.fieldlab_parts
    names = parts["body_labels"]
    assert len(names) == 2 if not three_d else len(names) == 3
    assert parts["ticks"] and parts["legend"] is not None
    on_screen = set(map(id, scene.mobjects))
    for label in [*names, *parts["ticks"], *parts["axis_labels"]]:
        assert id(label) in on_screen
        if three_d:
            assert label.is_fixed_orientation and not label.depth_test
    for overlay in (parts["title"], parts["legend"]):
        if overlay is not None:
            assert overlay.is_fixed_in_frame and id(overlay) in on_screen
    # names on top: OpenGL draws in scene order, so they come after every layer and body;
    # point charges come after every layer and before the names (each body is its own mobject)
    order = [id(mob) for mob in scene.mobjects]
    first_name = min(order.index(id(n)) for n in parts["names"])
    points = parts["points"]
    assert len(points) == len(parts["bodies"])                  # problem 4: point charges only
    first_point = min(order.index(id(p)) for p in points)
    for group, _ in parts["layers"]:
        assert order.index(id(group)) < first_point
    assert max(order.index(id(p)) for p in points) < first_name


def test_names_are_drawn(tmp_path):
    with_names = _bright(render_opengl(problem_4(), tmp_path))
    without = _bright(render_opengl(problem_4(labels=False), tmp_path))
    # labels=False hides the three charge names (about 80 bright pixels each at this size)
    assert with_names - without > 150


def test_camera_matches_the_view(tmp_path):
    from fieldlab.viz.scene import OPENGL_THETA_OFFSET

    def check(scene):
        theta, phi, _ = np.degrees(scene.camera.euler_angles)
        assert phi == pytest.approx(60) and theta == pytest.approx(-30 + OPENGL_THETA_OFFSET)
        assert np.allclose(scene.fieldlab_start_camera, scene.camera.model_matrix)

    render_opengl(problem_4().camera(phi=60, theta=-30), tmp_path, check)


def test_text_is_drawn_thin_and_without_an_outline(tmp_path):
    """Letter weight (design D1): glyphs have no stroke under OpenGL (a stroke behind the fill is
    drawn over it there), and text is drawn with the thinner anti-aliasing margin."""
    from fieldlab.viz.scene import OPENGL_TEXT_ANTI_ALIAS

    def check(scene):
        parts = scene.fieldlab_parts
        swatches = {id(row[0]) for row in parts["legend"]}
        texts = [*parts["body_labels"], *parts["ticks"], parts["title"], parts["legend"]]
        for mob in texts:
            assert mob.fieldlab_text
            glyphs = [g for g in mob.get_family() if g.has_points() and id(g) not in swatches]
            for glyph in glyphs:
                assert np.all(np.asarray(glyph.get_stroke_width()) == 0)
        assert scene.renderer.fieldlab_thin_text and OPENGL_TEXT_ANTI_ALIAS < 1.5

    render_opengl(dipole_section(), tmp_path, check)


def test_large_text_under_opengl(tmp_path):
    """text_size (sizes-and-opacity design D6) under OpenGL: names 1.25 times as tall, fixed in
    orientation and drawn last, text still thin."""
    seen = {}

    def heights(key):
        def check(scene):
            seen[key] = [n.height for n in scene.fieldlab_parts["body_labels"]]
            if key == "large":
                _check_parts(scene, three_d=True)
                assert scene.renderer.fieldlab_thin_text
                assert all(n.fieldlab_text for n in scene.fieldlab_parts["body_labels"])
        return check

    render_opengl(problem_4(), tmp_path, heights("medium"))
    frame = render_opengl(problem_4(text_size="large"), tmp_path, heights("large"))
    assert _bright(frame) > 0
    assert np.allclose(np.array(seen["large"]) / np.array(seen["medium"]), 1.25, rtol=1e-3)


def test_half_transparent_layers_under_opengl(tmp_path):
    """Layer width and opacity (sizes-and-opacity design D6) under OpenGL: the scene builds, and
    where the lines run the frame is darker than with opaque lines."""
    def section(**look):
        s = System()
        s.add(PointCharge(1 * nC, at=(-5 * cm, 0, 0), name="Q1"))
        s.add(PointCharge(-1 * nC, at=(5 * cm, 0, 0), name="Q2"))
        lines = {"opacity": 0.5 if look else 1.0}
        values = {"opacity": 0.4 if look else 1.0}
        return (s.view(cross_section="z=0").title("Дипол")
                .field_lines(width="thin", **lines).equipotentials(labels=True, **values))

    def check(scene):
        _check_parts(scene, three_d=False)
        assert scene.fieldlab_view.layer_styles[0].opacity == (0.5 if faded else 1.0)

    faded = False
    opaque = render_opengl(section(), tmp_path, check).astype(float)
    faded = True
    light = render_opengl(section(faded=True), tmp_path, check).astype(float)
    drawn = opaque.max(axis=2) > 60          # lines, arrowheads, text and bodies
    changed = np.abs(opaque - light).max(axis=2) > 20
    assert changed.sum() > 500               # the lines and values changed, not just a few pixels
    assert light[drawn].mean() < 0.85 * opaque[drawn].mean()
    assert light[changed].max(axis=1).mean() < opaque[changed].max(axis=1).mean()


def test_heads_are_crossed_under_opengl(tmp_path):
    """Crossed arrowheads (crossed-arrowheads D2) under OpenGL: each arrow of the field vectors
    and the forces, and each component's head, has two triangles with one tip, across each
    other."""
    import manim

    from tests.viz.test_look import _apex_and_base

    def check(scene):
        heads, expected = 0, 0
        for layer, (group, _) in zip(scene.fieldlab_view.layers, scene.fieldlab_parts["layers"],
                                     strict=True):
            if layer.kind not in ("vectors", "forces"):
                continue
            expected += len(layer.starts) if layer.kind == "vectors" else sum(
                1 + len(a.components) for a in layer.arrows if not a.zero)
            for mob in group:
                if isinstance(mob, manim.Arrow) or (isinstance(mob, manim.VGroup) and all(
                        isinstance(t, manim.Polygram) for t in mob)):
                    assert len(mob.submobjects) == 2
                    (t1, b1, c1), (t2, b2, c2) = map(_apex_and_base, mob.submobjects)
                    assert np.allclose(t1, t2, atol=1e-6)
                    assert abs((b1 - c1) @ (b2 - c2)) < 1e-6
                    heads += 1
        assert heads == expected >= 3          # A's arrow, F on Q3 and its component(s)

    frame = render_opengl(problem_4().field_vectors(at=[(0, A, 0)]), tmp_path, check)
    assert _bright(frame) > 0


@pytest.mark.parametrize("make", [problem_4, dipole_section], ids=["3d", "section"])
def test_without_axes_under_opengl(make, tmp_path):
    """optional-axes task 2.2: no axis mobjects, the names and overlay as with axes."""
    def check(scene):
        parts = scene.fieldlab_parts
        assert len(parts["axes"]) == 0 and parts["axis_labels"] == [] and parts["ticks"] == []
        assert parts["body_labels"] and parts["legend"] in scene.mobjects
        assert all(lab in scene.mobjects for lab in parts["body_labels"])
        if make is dipole_section:
            assert parts["title"] in scene.mobjects

    frame = render_opengl(make(axes=False), tmp_path, check)
    assert _bright(frame) > 0


@pytest.mark.parametrize("make", [problem_4, dipole_section], ids=["3d", "section"])
def test_print_theme_under_opengl(make, tmp_path):
    """svg-and-print-theme: white paper, dark text and the print colours under OpenGL too."""
    from fieldlab.viz import style

    seen = {}

    def check(scene):
        parts = scene.fieldlab_parts
        seen["axes"] = {sub.get_stroke_color().to_hex().upper()[:7]
                        for sub in parts["axes"].get_family() if sub.has_points()}
        seen["names"] = {sub.get_fill_color().to_hex().upper()[:7]
                         for lab in parts["body_labels"] for sub in lab.get_family()
                         if sub.has_points()}

    frame = render_opengl(make(theme="print"), tmp_path, check)
    assert (frame[:4, :4] == 255).all()                     # white paper
    assert seen["axes"] == {style.PRINT.axes} and seen["names"] == {"#000000"}
    screen = render_opengl(make(), tmp_path)
    assert (screen[:4, :4] == 0).all()                      # the screen theme stays black
