"""Body shapes, cuts and projections (visual-layers "Bodies"; system-view "Cross-section";
design D9, D10)."""

import numpy as np
import pytest

from fieldlab import (
    Arc,
    Ball,
    Disc,
    InfiniteLine,
    LineSegment,
    PointCharge,
    Ring,
    SphereSurface,
    Strip,
    cos,
)
from fieldlab.coords import phi
from fieldlab.units import deg, m, pC
from fieldlab.viz import shapes as sh
from fieldlab.viz import style
from fieldlab.viz.region import Plane, auto_region, explicit_region

A = 0.2 * m
REGION = explicit_region(((-0.5, 0.5), (-0.5, 0.5), (-0.5, 0.5)))


def problem_4():
    return [PointCharge(20 * pC, at=(-A, 0, 0)), PointCharge(20 * pC, at=(A, 0, 0)),
            PointCharge(-50 * pC, at=(0, 2 * A, 0))]


def test_point_charge_radii_of_problem_4():
    charges = problem_4()
    q_max = max(abs(q.Q) for q in charges)
    radii = [sh.body_shape(q, f"Q{i}", REGION, q_max=q_max).primitives[0].radius
             for i, q in enumerate(charges)]
    assert radii[2] == max(radii)
    assert radii[0] == pytest.approx(radii[2] * (20 / 50) ** (1 / 3))
    tiny = PointCharge(1e-3 * pC)
    r_tiny = sh.body_shape(tiny, "q", REGION, q_max=q_max).primitives[0].radius
    assert r_tiny == pytest.approx(style.MIN_POINT_RADIUS_RATIO * radii[2])


def test_signs_of_point_charges():
    values = [sh.body_shape(q, "Q", REGION, q_max=50e-12).primitives[0].value
              for q in problem_4()]
    assert [style.charge_color(v) for v in values] == [style.POSITIVE, style.POSITIVE,
                                                       style.NEGATIVE]


def test_infinite_line_spans_region_and_fades():
    pieces = sh.body_shape(InfiniteLine(1e-9), "L", REGION).primitives
    z = np.concatenate([p.points[:, 2] for p in pieces])
    assert z.min() == pytest.approx(-0.5) and z.max() == pytest.approx(0.5)
    ops = [p.opacity for p in pieces]
    assert len(pieces) == 2 * style.FADE_PIECES + 1
    assert ops[style.FADE_PIECES] == 1.0
    assert ops[:style.FADE_PIECES] == sorted(ops[:style.FADE_PIECES])     # rising
    assert ops[0] < 0.1 and ops[-1] < 0.1


def test_non_uniform_ring_colours():
    ring = Ring(0.1, Q_prime=1e-9 * cos(phi))
    line = sh.body_shape(ring, "R", REGION).primitives[0]
    phis = np.arctan2(line.points[:, 1], line.points[:, 0])
    assert np.all(line.values[np.cos(phis) > 0.1] > 0)
    assert np.all(line.values[np.cos(phis) < -0.1] < 0)
    near_90 = np.abs(np.cos(phis)) < 0.05
    assert np.all(np.abs(line.values[near_90]) < 0.06 * line.scale)
    assert style.charge_color(line.values[np.argmax(line.values)], line.scale) == style.POSITIVE


def test_uniform_body_has_pure_colour():
    seg = sh.body_shape(LineSegment((0, 0, 0), (0.1, 0, 0), Q=-1e-9), "S", REGION)
    assert seg.primitives[0].scale is None


@pytest.mark.parametrize("source", [
    LineSegment((0, 0, 0), (0.1, 0, 0), Q=1e-9), Ring(0.1, Q=1e-9), Arc(0.1, (0, 90 * deg), Q=1e-9),
    Disc(0.1, Q=1e-9), SphereSurface(0.1, Q=1e-9), Ball(0.1, Q=1e-9),
    Strip(1e-9, x=(-0.1, 0.1), y=0),
], ids=repr)
def test_every_body_has_primitives_and_label(source):
    shape = sh.body_shape(source, "B", REGION)
    assert shape.primitives and shape.label_anchor is not None


def test_extent_points_and_region():
    pts = sh.extent_points(problem_4())
    region = auto_region(pts)
    assert np.all(region.contains(np.array([[-A, 0, 0], [A, 0, 0], [0, 2 * A, 0]])))
    # a single infinite line: its point nearest to itself → 1 m half-width
    single = auto_region(sh.extent_points([InfiniteLine(1e-9, through=(0.1, 0, 0))]))
    assert np.allclose(single.sides, 2.0)
    # two parallel lines 2d apart: sized from their distance
    two = sh.extent_points([InfiniteLine(1e-9, through=(-0.05, 0, 0)),
                            InfiniteLine(-1e-9, through=(0.05, 0, 0))])
    assert np.ptp(two[:, 0]) == pytest.approx(0.1)
    # a strip: both edges
    strip = sh.extent_points([Strip(1e-9, x=(-0.03, 0.03), y=-0.01)])
    assert np.ptp(strip[:, 0]) == pytest.approx(0.06)


def test_charge_center():
    arc = Arc(0.1, (0, 180 * deg), Q=1e-9)
    c = sh.charge_center(arc)
    assert c[0] == pytest.approx(0, abs=1e-12) and c[1] == pytest.approx(2 * 0.1 / np.pi)
    assert np.allclose(sh.charge_center(PointCharge(1, at=(1, 2, 3))), (1, 2, 3))


# -- cross-sections -------------------------------------------------------------------------------
Z0 = Plane(2, 0.0)


def _cut(source, plane=Z0, region=REGION):
    return sh.cut_shape(sh.body_shape(source, "B", region), plane, region)


def test_infinite_line_end_on_is_one_dot():
    cut = _cut(InfiniteLine(1e-9, through=(0.1, 0.05, 0)))
    assert not cut.faded and len(cut.primitives) == 1
    dot = cut.primitives[0]
    assert isinstance(dot, sh.Dot) and np.allclose(dot.position, (0.1, 0.05, 0))


def test_strip_cut_is_a_segment():
    a, h = 0.05, 0.02
    cut = _cut(Strip(1e-9, x=(-a, a), y=-h))
    assert len(cut.primitives) == 1
    line = cut.primitives[0]
    assert isinstance(line, sh.Polyline)
    xs = line.points[:, 0]
    assert xs.min() == pytest.approx(-a) and xs.max() == pytest.approx(a)
    assert np.allclose(line.points[:, 1], -h) and np.allclose(line.points[:, 2], 0)


def test_ball_cut_is_a_disc():
    cut = _cut(Ball(0.1, Q=1e-9, center=(0, 0, 0.06)))
    disc = cut.primitives[0]
    assert isinstance(disc, sh.FilledDisc)
    assert disc.radius == pytest.approx(np.sqrt(0.1**2 - 0.06**2))


def test_charge_off_plane_is_faded_projection():
    cut = _cut(PointCharge(1e-9, at=(0.05, 0, 0.1)))
    assert cut.faded
    dot = cut.primitives[0]
    assert dot.opacity == style.PROJECTION_OPACITY and np.allclose(dot.position, (0.05, 0, 0))


def test_body_in_plane_drawn_in_full():
    ring = Ring(0.1, Q=1e-9)                        # lies in z = 0
    cut = _cut(ring)
    assert not cut.faded and isinstance(cut.primitives[0], sh.Polyline)
    assert len(cut.primitives[0].points) > 100


def test_ring_crossing_plane_gives_two_dots():
    ring = Ring(0.1, Q=1e-9, normal=(1, 0, 0))      # in the plane x = 0, crosses z = 0 twice
    cut = _cut(ring)
    assert len(cut.primitives) == 2 and all(isinstance(p, sh.Dot) for p in cut.primitives)
    ys = sorted(p.position[1] for p in cut.primitives)
    assert ys == pytest.approx([-0.1, 0.1])


def test_disc_crossing_plane_gives_a_segment():
    disc = Disc(0.1, Q=1e-9, normal=(0, 1, 0))      # in the plane y = 0
    cut = _cut(disc)
    lines = [p for p in cut.primitives if isinstance(p, sh.Polyline)]
    xs = np.concatenate([line.points[:, 0] for line in lines])
    assert xs.min() == pytest.approx(-0.1, abs=1e-3) and xs.max() == pytest.approx(0.1, abs=1e-3)
