"""The default look (sizes-and-opacity design D1–D3): names and forces stand out, the field comes
second, values and ticks last; small point charges; names on top; no crowded values."""

import numpy as np
import pytest

from fieldlab import PointCharge, System
from fieldlab.units import m, uC
from fieldlab.viz import style

pytestmark = pytest.mark.viz
D = 0.01 * m


def three_charges(**options):
    """The user's charges (elektrostatika/src/point_charges.py)."""
    s = System("air")
    s.add(PointCharge(1 * uC, (-D, 0, 0), name="Q1"))
    s.add(PointCharge(1 * uC, (D, 0, 0), name="Q2"))
    s.add(PointCharge(-1 * uC, (0, D, 0), name="Q3"))
    return s.view(**options).field_lines().equipotentials(labels=True).forces()


def build(view, tmp_path, check, quality="low_quality"):
    """Render the view's scene with Cairo (a still) and run ``check(scene)``."""
    import manim

    cls = view.scene_class()
    cls.animate_layers = False
    with manim.tempconfig({"format": "png", "quality": quality, "verbosity": "ERROR",
                           "media_dir": str(tmp_path / "media"), "disable_caching": True,
                           "progress_bar": "none"}):
        scene = cls()
        scene.render()
        return check(scene)


def _layer(scene, kind):
    computed = scene.fieldlab_view
    for layer, (group, labels) in zip(computed.layers, scene.fieldlab_parts["layers"],
                                      strict=True):
        if layer.kind == kind:
            return layer, group, labels
    raise AssertionError(f"no {kind} layer")


def test_names_and_forces_stand_out(tmp_path):
    def check(scene):
        _, _, values = _layer(scene, "equipotentials")
        _, _, forces = _layer(scene, "forces")
        names = scene.fieldlab_parts["body_labels"]
        assert values and forces and len(names) == 3
        tallest_value = max(v.height for v in values)
        for label in [*names, *forces]:
            assert label.height > 2 * tallest_value
        _, equipotentials, _ = _layer(scene, "equipotentials")
        _, lines, _ = _layer(scene, "lines")
        eq_width = max(mob.get_stroke_width() for mob in equipotentials)
        line_width = min(mob.get_stroke_width() for mob in lines if mob.get_stroke_width() > 0)
        assert eq_width < line_width

    build(three_charges(cross_section="z=0"), tmp_path, check)


def _dots(computed):
    return [p for body in computed.bodies for p in body.primitives if hasattr(p, "radius")]


def _start_distances(computed, ends=False):
    """Distance of each field line's start (with ``ends``, also its end) from the nearest
    charge, and that charge's dot."""
    dots = _dots(computed)
    centres = np.array([d.position for d in dots])
    lines = next(layer for layer in computed.layers if layer.kind == "lines")
    out = []
    for line in lines.lines:
        for end in (line[0], line[-1]) if ends else (line[0],):    # oriented along E
            dist = np.linalg.norm(centres - end, axis=1)
            i = int(dist.argmin())
            out.append((dist[i], dots[i]))
    return out


def test_small_point_charges_and_lines_from_their_surface():
    from fieldlab.viz.geometry.lines import POINT_SEED_DISTANCE

    computed = three_charges(cross_section="z=0").compute()
    size = computed.region.size
    dots = _dots(computed)
    assert len(dots) == 3
    assert max(d.radius for d in dots) == pytest.approx(style.POINT_CHARGE_RADIUS * size)
    assert max(d.radius for d in dots) > POINT_SEED_DISTANCE * 0.01 * size
    starts = [dist / dot.radius for dist, dot in _start_distances(computed)
              if dist < 1.01 * dot.radius]
    assert len(starts) >= 16                   # every line leaves a positive charge's surface
    assert all(r == pytest.approx(1.0, abs=1e-6) for r in starts)


def test_lines_from_a_weak_charge_keep_the_accurate_distance():
    """A sphere smaller than 1.05 d_min: lines start at 1.05 d_min, never closer."""
    from fieldlab.viz.geometry.lines import POINT_SEED_DISTANCE

    s = System("air")
    s.add(PointCharge(1 * uC, (-D, 0, 0), name="Q1"))
    s.add(PointCharge(0.02 * uC, (D, 0, 0), name="Q2"))
    computed = s.view(cross_section="z=0").field_lines(count=40).compute()
    d_min = 0.01 * computed.region.size
    weak = min(_dots(computed), key=lambda d: d.radius)
    assert weak.radius < POINT_SEED_DISTANCE * d_min
    near = [dist for dist, dot in _start_distances(computed, ends=True)
            if dot is weak and dist < 2 * d_min]
    assert near and all(dist >= POINT_SEED_DISTANCE * d_min * (1 - 1e-6) for dist in near)


@pytest.mark.parametrize("options", [{}, {"cross_section": "z=0"}], ids=["3d", "section"])
def test_names_are_drawn_on_top(tmp_path, options):
    def check(scene):
        parts = scene.fieldlab_parts
        names = parts["names"]
        assert len(names) == 6                      # three charges, three force labels
        camera = scene.renderer.camera
        order = camera.get_mobjects_to_display(scene.mobjects)
        name_ids = {id(sub) for n in names for sub in n.get_family()}
        drawn = [id(mob) for mob in order]
        first_name = min(i for i, mid in enumerate(drawn) if mid in name_ids)
        field = {id(sub) for group, _ in parts["layers"] for sub in group.get_family()}
        field |= {id(sub) for sub in parts["bodies"].get_family()}
        assert all(i < first_name for i, mid in enumerate(drawn) if mid in field)

        # pixels: where a charge's (white) name has ink, the full picture is white too
        body_names = parts["body_labels"]
        camera.reset()
        camera.capture_mobjects(body_names)
        mask = camera.pixel_array[..., :3].min(axis=2) > 200
        camera.reset()
        camera.capture_mobjects(scene.mobjects)
        full = camera.pixel_array[..., :3]
        assert mask.sum() > 50
        assert (full[mask].min(axis=1) > 180).mean() > 0.95

    build(three_charges(**options), tmp_path, check)


def _boxes_overlap(a, b):
    return not (a.get_right()[0] < b.get_left()[0] or b.get_right()[0] < a.get_left()[0]
                or a.get_top()[1] < b.get_bottom()[1] or b.get_top()[1] < a.get_bottom()[1])


@pytest.mark.parametrize("options", [{}, {"cross_section": "z=0"}], ids=["3d", "section"])
def test_crowded_values_are_left_out(tmp_path, options):
    def check(scene):
        parts = scene.fieldlab_parts
        layer, _, _ = _layer(scene, "equipotentials")
        values, names = parts["values"], parts["names"]
        assert 0 < len(values) < len(layer.labels)          # some kept, some left out
        on_screen = set(map(id, scene.mobjects))
        assert all(id(v) in on_screen for v in values)
        levels = {level for level, _ in layer.lines}
        assert all(v.fieldlab_level in levels for v in values)
        for i, v in enumerate(values):
            for other in [*values[i + 1:], *names]:
                if "cross_section" in options:
                    assert not _boxes_overlap(v, other)
                else:
                    assert np.linalg.norm(v.get_center() - other.get_center()) >= \
                        min(v.width, getattr(other, "width", v.width)) * (1 - 1e-9)

    build(three_charges(**options), tmp_path, check)


def weak_and_strong(**options):
    """10 nC next to −0.3 nC: the weak charge's dot is small, and its force arrow starts on it."""
    from fieldlab.units import cm, nC

    s = System("air")
    s.add(PointCharge(10 * nC, (-5 * cm, 0, 0), name="Q1"))
    s.add(PointCharge(-0.3 * nC, (5 * cm, 0, 0), name="Q2"))
    return s.view(**options).field_lines().forces()


@pytest.mark.parametrize("options", [{}, {"cross_section": "z=0"}], ids=["3d", "section"])
def test_point_charges_are_drawn_above_force_arrows(tmp_path, options):
    def check(scene):
        parts = scene.fieldlab_parts
        points, names = parts["points"], parts["names"]
        assert len(points) == 2
        camera = scene.renderer.camera
        drawn = [id(mob) for mob in camera.get_mobjects_to_display(scene.mobjects)]
        point_ids = {id(sub) for p in points for sub in p.get_family()}
        name_ids = {id(sub) for n in names for sub in n.get_family()}
        field = {id(sub) for group, _ in parts["layers"] for sub in group.get_family()}
        first_point = min(i for i, mid in enumerate(drawn) if mid in point_ids)
        last_point = max(i for i, mid in enumerate(drawn) if mid in point_ids)
        first_name = min(i for i, mid in enumerate(drawn) if mid in name_ids)
        assert all(i < first_point for i, mid in enumerate(drawn) if mid in field)
        assert last_point < first_name

        if not options:
            import manim
            assert all(isinstance(p[0], manim.Sphere) for p in points)   # not a flat dot
        # pixels: the weak charge's dot looks the same in the full picture (except under names)
        weak = points[1]
        camera.reset()
        camera.capture_mobjects([weak])
        alone = camera.pixel_array[..., :3].astype(int)
        # the dot's core: its lit pixels less a one-pixel rim (anti-aliased edge pixels blend
        # with whatever lies behind)
        lit = alone.max(axis=2) > 30
        mask = lit.copy()
        mask[1:] &= lit[:-1]
        mask[:-1] &= lit[1:]
        mask[:, 1:] &= lit[:, :-1]
        mask[:, :-1] &= lit[:, 1:]
        # names are drawn on top, with a dark outline: leave out the pixels of their boxes
        import manim

        for name in names:
            corners = np.array([name.get_corner(manim.DL), name.get_corner(manim.UR)])
            if hasattr(camera, "project_points") and name in camera.fixed_orientation_mobjects:
                corners += camera.project_point(name.get_center()) - name.get_center()
            (x0, y1), (x1, y0) = camera.points_to_pixel_coords(name, corners)[:, :2]
            mask[max(y0 - 2, 0):y1 + 3, max(x0 - 2, 0):x1 + 3] = False
        camera.reset()
        camera.capture_mobjects(scene.mobjects)
        full = camera.pixel_array[..., :3].astype(int)
        assert mask.sum() > 20
        same = np.abs(full[mask] - alone[mask]).max(axis=1) < 40
        assert same.mean() > 0.95

    build(weak_and_strong(**options), tmp_path, check, quality="medium_quality")


@pytest.mark.parametrize("options", [{}, {"cross_section": "z=0"}], ids=["3d", "section"])
def test_legend_is_in_the_bottom_right_corner(tmp_path, options):
    import manim

    def check(scene):
        parts = scene.fieldlab_parts
        legend = parts["legend"]
        half_w, half_h = manim.config.frame_width / 2, manim.config.frame_height / 2
        assert legend.get_right()[0] == pytest.approx(half_w - 0.3, abs=1e-6)
        assert legend.get_bottom()[1] == pytest.approx(-half_h + 0.3, abs=1e-6)
        assert legend.get_top()[1] < 0                    # well below the title
        for row in legend:
            text = row[1]
            assert max(sub.font_size for sub in text.get_family()
                       if hasattr(sub, "font_size")) <= style.LEGEND_SIZE * 1.15 + 1e-6
        if "cross_section" in options:
            plot = [parts["axes"], *parts["axis_labels"], *parts["ticks"], parts["bodies"],
                    *parts["body_labels"], *(g for g, _ in parts["layers"] if len(g)),
                    *(lab for _, labs in parts["layers"] for lab in labs)]
            assert not any(_boxes_overlap(legend, mob) for mob in plot)

    build(three_charges(**options), tmp_path, check)


# -- removed layers (remove-layers design D2, task 1.2) -------------------------------------------
def test_a_cleared_view_draws_bodies_axes_and_title(tmp_path):
    from tests.viz.test_cairo_unchanged import problem_4_3d

    view = problem_4_3d().title("Задатак 4").equipotentials().clear()

    def check(scene):
        parts = scene.fieldlab_parts
        assert parts["layers"] == [] and parts["legend"] is None
        assert parts["title"] is not None and len(parts["bodies"]) == 3
        assert len(parts["body_labels"]) == 3 and len(parts["axes"]) > 0
        assert parts["ticks"]
        assert all(mob in scene.mobjects for mob in (parts["title"], parts["axes"]))

    build(view, tmp_path, check)


def test_removed_field_lines_leave_the_legend(tmp_path):
    from tests.viz.test_cairo_unchanged import dipole_section

    view = dipole_section().remove("field_lines")

    def check(scene):
        kinds = [layer.kind for layer in scene.fieldlab_view.layers]
        assert kinds == ["equipotentials", "vectors"]
        assert [e.kind for e in scene.fieldlab_view.legend] == ["equipotentials", "vectors"]
        assert len(scene.fieldlab_parts["legend"]) == 2

    build(view, tmp_path, check)


# -- arrows at given points (longer-point-arrows D2, D3) -------------------------------------------

def one_charge_and_m(**options):
    """A charge at the origin and M where E points up and to the right (as in a cross-section)."""
    s = System("air")
    s.add(PointCharge(1 * uC, (0, 0, 0), name="Q"))
    M = (2 * D, 2 * D, 0)
    return s.view(**options).point(M, "M").field_vectors(at=[M]), M


def test_arrow_at_a_point_keeps_a_short_arrows_head(tmp_path):
    view, _ = one_charge_and_m(cross_section="z=0")

    def check(scene):
        layer, group, _ = _layer(scene, "vectors")
        region = scene.fieldlab_view.region
        arrow, = group
        scale = region.scale
        assert layer.lengths[0] == pytest.approx(0.15 * region.size)
        # the head of an 8% arrow, not 35% of this one
        assert arrow.get_tip().length == pytest.approx(0.35 * 0.08 * region.size * scale, rel=1e-3)
        assert arrow.get_tip().length < 0.35 * layer.lengths[0] * scale * 0.6

    build(view, tmp_path, check)


def _label_and_arrow_on_screen(scene):
    """The point's label box and the arrow's tail and tip, projected as the picture shows them."""
    builder = scene.fieldlab_builder
    _, _, (label,) = _layer(scene, "point")
    _, (arrow,), _ = _layer(scene, "vectors")
    tail, tip = builder._project([arrow.get_start(), arrow.get_end()])
    centre = builder._project(label.get_center())[0]
    half = np.array([label.width, label.height]) / 2
    return centre, half, tail, tip


def _segment_touches_box(centre, half, tail, tip):
    pts = tail + (tip - tail) * np.linspace(0, 1, 200)[:, None]
    return bool(np.any(np.all(np.abs(pts - centre) <= half, axis=1)))


def _view_009():
    from tests.test_gallery import load

    ex = load("zadatak_009")
    return ex.make_view(ex.make_system())


@pytest.mark.parametrize("which", ["009", "3d", "section"])
def test_point_label_is_clear_of_the_arrow_at_the_point(tmp_path, which):
    if which == "009":
        view = _view_009()
    elif which == "3d":
        view, _ = one_charge_and_m()          # E along today's label offset (+x, +y)
    else:
        view, _ = one_charge_and_m(cross_section="z=0")

    def check(scene):
        centre, half, tail, tip = _label_and_arrow_on_screen(scene)
        assert np.linalg.norm(tip - tail) > 0.5          # a long arrow, so the test means something
        assert not _segment_touches_box(centre, half, tail, tip)
        return centre - tail

    offset = build(view, tmp_path, check)
    if which == "section":
        # E points up and to the right here, so the label left today's place (up and right)
        assert not (offset[0] > 0 and offset[1] > 0)


def test_point_label_without_an_arrow_stays_where_it_was(tmp_path):
    s = System("air")
    s.add(PointCharge(1 * uC, (0, 0, 0), name="Q"))
    M = (2 * D, 2 * D, 0)
    view = s.view(cross_section="z=0").point(M, "M").field_vectors(at=[(-2 * D, 0, 0)])

    def check(scene):
        builder = scene.fieldlab_builder
        _, _, (label,) = _layer(scene, "point")
        dot = scene.fieldlab_parts["layers"][0][0][0]
        return builder._project(label.get_center())[0] - builder._project(dot.get_center())[0]

    offset = build(view, tmp_path, check)
    assert offset[0] > 0 and offset[1] > 0          # up and to the right, as before
    assert offset[0] == pytest.approx(offset[1], rel=0.05)


# -- crossed arrowheads in 3D (crossed-arrowheads D1–D3) -------------------------------------------
def problem_4_every_head(**options):
    """Book problem 4 with every kind of arrowhead: an arrow at a point, a force with its
    components, field lines (and the axes)."""
    a = 0.2 * m
    s = System()
    s.add(PointCharge(20e-12, at=(-a, 0, 0), name="Q1"))
    s.add(PointCharge(20e-12, at=(a, 0, 0), name="Q2"))
    q3 = s.add(PointCharge(-50e-12, at=(0, 2 * a, 0), name="Q3"))
    return (s.view(**options).field_lines().forces(on=q3, components=True)
            .field_vectors(at=[(0, a, 0)]))


def _heads(scene):
    """Every arrowhead as the list of its triangles, by kind, and how many heads each kind has
    (from the computed view, so a head that is missed fails the test)."""
    import manim

    def triangles(mob):
        if isinstance(mob, manim.Arrow):
            return list(mob.submobjects)
        if isinstance(mob, manim.Polygram):
            return [mob]
        if isinstance(mob, manim.VGroup) and all(isinstance(t, manim.Polygram) for t in mob):
            return list(mob)
        return None

    heads, expected = {}, {}
    groups = {"axes": scene.fieldlab_parts["axes"]}
    present = {layer.kind for layer in scene.fieldlab_view.layers}
    for kind in present & {"vectors", "lines", "forces"}:
        layer, group, _ = _layer(scene, kind)
        groups[kind] = group
        if kind == "vectors":
            expected[kind] = len(layer.starts)
        elif kind == "lines":
            expected[kind] = len(layer.arrows)
        else:
            expected[kind] = sum(1 + len(a.components) for a in layer.arrows if not a.zero)
    expected["axes"] = len(scene.fieldlab_view.axes)
    for kind, group in groups.items():
        heads[kind] = [t for t in map(triangles, group) if t is not None]
    return heads, expected


def _apex_and_base(tri):
    """A head's tip and its two base corners: the tip is opposite the shortest side."""
    v = np.asarray(tri.get_vertices(), dtype=float)[:3]
    sides = [np.linalg.norm(v[(i + 1) % 3] - v[(i + 2) % 3]) for i in range(3)]
    i = int(np.argmin(sides))
    return v[i], v[(i + 1) % 3], v[(i + 2) % 3]


def _width_ratio(triangles, project):
    """The projected width of a head across its projected axis, over its face-on width.
    ``project`` maps scene points to 2D; the face-on width is the first triangle's base, at the
    scale ``project`` gives a segment through the tip seen face-on (its ``scale`` attribute)."""
    apex, b1, b2 = _apex_and_base(triangles[0])
    corners = np.vstack([np.vstack(_apex_and_base(t)) for t in triangles])
    xy = project(np.vstack([apex, (b1 + b2) / 2, corners]))
    axis = xy[0] - xy[1]
    axis /= np.linalg.norm(axis)
    across = np.array([-axis[1], axis[0]])
    w = xy[2:] @ across
    return (w.max() - w.min()) / (np.linalg.norm(b1 - b2) * project.scale(apex))


def _orthographic(v):
    """Projection along the unit direction ``v`` onto the plane perpendicular to it."""
    e1 = np.cross(v, [0.0, 0, 1] if abs(v[2]) < 0.9 else [1.0, 0, 0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(v, e1)

    def project(points):
        return np.asarray(points) @ np.array([e1, e2]).T

    project.scale = lambda _: 1.0
    return project


def _fibonacci_sphere(n=200):
    k = np.arange(n) + 0.5
    z = 1 - 2 * k / n
    phi = np.pi * (1 + 5 ** 0.5) * k
    r = np.sqrt(1 - z ** 2)
    return np.column_stack([r * np.cos(phi), r * np.sin(phi), z])


@pytest.mark.parametrize("which", ["problem_4", "along_1_1_0"])
def test_every_head_in_3d_is_crossed_and_readable_from_every_side(tmp_path, which):
    view = problem_4_every_head() if which == "problem_4" else one_charge_and_m()[0]
    directions = [_orthographic(v) for v in _fibonacci_sphere()]

    def check(scene):
        heads, expected = _heads(scene)
        kinds = ("vectors", "lines", "forces", "axes") if which == "problem_4" else ("vectors",)
        for kind in kinds:
            assert len(heads[kind]) == expected[kind] > 0, kind
            for head in heads[kind]:
                assert len(head) == 2, kind
                (t1, b1, c1), (t2, b2, c2) = map(_apex_and_base, head)
                axis = t1 - (b1 + c1) / 2
                w1, w2 = (b1 - c1) / np.linalg.norm(b1 - c1), (b2 - c2) / np.linalg.norm(b2 - c2)
                scale = np.linalg.norm(axis)
                # the same tip and axis, and widths across each other and the arrow
                assert np.linalg.norm(t1 - t2) < 1e-6 * scale + 1e-9
                assert np.linalg.norm((b1 + c1) / 2 - (b2 + c2) / 2) < 1e-6 * scale + 1e-9
                assert abs(w1 @ w2) < 1e-6
                assert abs(w1 @ axis) < 1e-6 * scale and abs(w2 @ axis) < 1e-6 * scale
                assert np.linalg.norm(b1 - c1) == pytest.approx(np.linalg.norm(b2 - c2))
                crossed = [_width_ratio(head, p) for p in directions]
                single = [_width_ratio(head[:1], p) for p in directions]
                assert min(crossed) >= 0.70, kind
                assert min(single) < 0.70          # one triangle alone fails: the test means it
        if which == "along_1_1_0":
            (arrow,) = _layer(scene, "vectors")[1]
            d = arrow.get_end() - arrow.get_start()
            assert d[2] == pytest.approx(0, abs=1e-9) and d[0] == pytest.approx(d[1])

    build(view, tmp_path, check)


def test_head_at_m_in_009_is_wide_with_the_starting_camera(tmp_path):
    from fieldlab.viz.scene import FOCAL_DISTANCE

    def check(scene):
        builder = scene.fieldlab_builder
        _, (arrow,), _ = _layer(scene, "vectors")

        def project(points):
            return builder._project(points)

        def scale(p):
            depth = (builder._rotation() @ p)[2]
            return FOCAL_DISTANCE / (FOCAL_DISTANCE - depth)

        project.scale = scale
        assert len(arrow.submobjects) == 2
        return _width_ratio(arrow.submobjects, project), _width_ratio(arrow.submobjects[:1],
                                                                       project)

    crossed, single = build(_view_009(), tmp_path, check)
    assert crossed >= 0.70
    assert single < crossed                 # the flat head alone is seen nearly edge-on


def test_heads_in_a_cross_section_are_single_triangles(tmp_path):
    import manim

    def check(scene):
        heads, expected = _heads(scene)
        for kind in ("vectors", "lines", "forces", "axes"):
            assert len(heads[kind]) == expected[kind] > 0, kind
            for head in heads[kind]:
                assert len(head) == 1, kind
        # field-line heads are plain triangles, as before (not a group of one)
        _, lines, _ = _layer(scene, "lines")
        assert any(type(mob) is manim.Polygon for mob in lines)
        assert not any(type(mob) is manim.VGroup for mob in lines)

    build(problem_4_every_head(cross_section="z=0"), tmp_path, check)


# -- a view without axes (optional-axes D1, task 2.1) ---------------------------------------------
def _without_axes(which):
    from tests.viz.test_cairo_unchanged import dipole_section, problem_4_3d

    return {"problem_4_3d": problem_4_3d, "dipole_section": dipole_section}[which](axes=False)


@pytest.mark.parametrize("which", ["problem_4_3d", "dipole_section"])
def test_a_view_without_axes(tmp_path, which):
    import manim

    def check(scene):
        parts = scene.fieldlab_parts
        assert len(parts["axes"]) == 0 and parts["axis_labels"] == [] and parts["ticks"] == []
        assert len(parts["bodies"]) >= 2 and len(parts["body_labels"]) == len(parts["bodies"])
        assert parts["legend"] is not None and len(parts["legend"]) > 0
        assert all(len(group) for group, _ in parts["layers"])
        if which == "dipole_section":
            assert parts["title"] is not None
        # the plot stays inside the frame and clear of the title and legend (design D1)
        half_w, half_h = manim.config.frame_width / 2, manim.config.frame_height / 2
        plot = [parts["bodies"], *parts["body_labels"],
                *(lab for _, labs in parts["layers"] for lab in labs)]
        if which == "dipole_section":
            plot += [g for g, _ in parts["layers"]]
        for mob in plot:
            assert -half_w - 1e-6 <= mob.get_left()[0] and mob.get_right()[0] <= half_w + 1e-6
            assert -half_h - 1e-6 <= mob.get_bottom()[1] and mob.get_top()[1] <= half_h + 1e-6
        if which == "dipole_section":
            overlay = [o for o in (parts["title"], parts["legend"]) if o is not None]
            assert not any(_boxes_overlap(o, mob) for o in overlay for mob in plot)

    build(_without_axes(which), tmp_path, check)


def test_a_cleared_view_without_axes(tmp_path):
    view = _without_axes("problem_4_3d").clear()

    def check(scene):
        parts = scene.fieldlab_parts
        assert parts["layers"] == [] and len(parts["axes"]) == 0 and parts["ticks"] == []
        assert len(parts["bodies"]) == 3 and len(parts["body_labels"]) == 3

    build(view, tmp_path, check)


# -- the print theme (svg-and-print-theme) --------------------------------------------------------
def _print_views():
    from fieldlab.units import cm, pC

    a = 20 * cm
    s4 = System()
    s4.add(PointCharge(20 * pC, at=(-a, 0, 0), name="Q1"))
    s4.add(PointCharge(20 * pC, at=(a, 0, 0), name="Q2"))
    q3 = s4.add(PointCharge(-50 * pC, at=(0, 2 * a, 0), name="Q3"))
    dipole = System()
    dipole.add(PointCharge(1 * pC, at=(-2 * cm, 0, 0), name="Q1"))
    dipole.add(PointCharge(-1 * pC, at=(2 * cm, 0, 0), name="Q2"))

    def problem_4(theme):
        return (s4.view(theme=theme).field_lines().forces(on=q3)
                .point((0, a, a), name="A"))

    def section(theme):
        return (dipole.view(cross_section="z=0", theme=theme).field_lines()
                .equipotentials(labels=True).forces().point((0, 1 * cm, 0), name="M"))

    return {"3d": problem_4, "section": section}


def _hex(color):
    return color.to_hex().upper()[:7]


def _colors(mob, stroke=True):
    """The colours of the drawn parts (with points) of ``mob``."""
    out = set()
    for sub in mob.get_family():
        if not sub.has_points():
            continue
        if stroke and sub.get_stroke_width() > 0 and sub.get_stroke_opacity() > 0:
            out.add(_hex(sub.get_stroke_color()))
        if sub.get_fill_opacity() > 0:
            out.add(_hex(sub.get_fill_color()))
    return out


@pytest.mark.parametrize("kind", ["3d", "section"])
def test_print_theme_colours(tmp_path, kind):
    make = _print_views()[kind]
    p = style.PRINT

    def check(scene):
        parts = scene.fieldlab_parts
        camera = scene.renderer.camera
        assert _hex(camera.background_color) == "#FFFFFF"
        camera.reset()
        camera.capture_mobjects(scene.mobjects)
        assert (camera.pixel_array[:4, :4, :3] == 255).all()          # white paper
        # text is black (its outline is the white background)
        title = [parts["title"]] if parts["title"] is not None else []
        for text in [*title, parts["legend"][0][1], *parts["body_labels"], *parts["names"]]:
            assert _colors(text, stroke=False) <= {"#000000", p.force}, text
        assert all(_colors(t, stroke=False) == {"#000000"} for t in title)
        assert _colors(parts["legend"][0][1], stroke=False) == {"#000000"}
        assert _colors(parts["axes"]) == {p.axes}
        assert all(_colors(lab, stroke=False) == {p.axes}
                   for lab in parts["axis_labels"] + parts["ticks"])
        for layer, (group, _) in zip(scene.fieldlab_view.layers, parts["layers"], strict=True):
            expected = {"lines": {p.lines}, "equipotentials": {p.equipotentials},
                        "forces": {p.force}, "point": {p.point}}[layer.kind]
            assert _colors(group) == expected, layer.kind
        body = _colors(parts["bodies"], stroke=False)
        assert p.positive in body and p.negative in body
        return [sub.points.copy() for sub in scene.mobjects for sub in sub.get_family()]

    printed = build(make("print"), tmp_path, check)
    screen = build(make("screen"), tmp_path,
                   lambda scene: [sub.points.copy() for sub in scene.mobjects
                                  for sub in sub.get_family()])
    # only the colours differ: every shape is where it is on screen
    assert len(printed) == len(screen)
    assert all(np.array_equal(a, b) for a, b in zip(printed, screen, strict=True))


def test_screen_theme_is_the_default_picture(tmp_path, monkeypatch):
    from fieldlab import settings

    monkeypatch.chdir(tmp_path)
    make = _print_views()["section"]
    first = make("screen").show(open=False).read_bytes()
    assert settings.theme == "screen"
    view = make(None)                                               # no argument: the setting
    assert view.theme == "screen" and view.show(open=False).read_bytes() == first
