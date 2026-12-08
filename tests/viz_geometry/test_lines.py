"""Field lines (visual-layers spec "Field lines"; design D6)."""

import time

import numpy as np
import pytest

from fieldlab import Disc, LineSegment, PointCharge, Ring, Strip, System, cos
from fieldlab.coords import phi, x
from fieldlab.units import nC, pC
from fieldlab.viz import shapes
from fieldlab.viz.geometry.lines import field_lines
from fieldlab.viz.region import Plane, explicit_region

from .helpers import angle_deg, problem_4, sampler_for

Z0 = Plane(2, 0.0)


def _layer(s, *, plane=None, cut_plane=None, count=None, region=None):
    sampler, region = sampler_for(s, region)
    q_max = max((abs(q.Q) for q in s.sources if isinstance(q, PointCharge)), default=None)
    bodies = [shapes.body_shape(b, s.name_of(b), region, q_max=q_max) for b in s.sources]
    if plane is not None:
        bodies = [shapes.cut_shape(b, plane, region) for b in bodies]
    layer = field_lines(sampler, region, bodies, count=count, plane=plane, cut_plane=cut_plane,
                        q_max=q_max)
    return layer, sampler, region


def _max_angle(layer, s, plane=None):
    worst = 0.0
    for line in layer.lines:
        mid = (line[1:] + line[:-1]) / 2
        E = s.E(mid)
        if plane is not None:
            E = plane.in_plane_part(E)
        worst = max(worst, float(angle_deg(np.diff(line, axis=0), E).max()))
    return worst


def test_counts_proportional_to_charge():
    s = System()
    s.add(PointCharge(2 * nC, at=(-0.1, 0, 0)))
    s.add(PointCharge(1 * nC, at=(0.1, 0, 0)))
    layer, _, _ = _layer(s, count=16)
    assert layer.starts_at.count(0) == 16 and layer.starts_at.count(1) == 8


def test_single_negative_charge_lines_point_towards_it():
    s = System()
    s.add(PointCharge(-1 * nC, at=(0.02, 0, 0)))
    layer, _sampler, _ = _layer(s)
    assert layer.traced_sign == -1 and len(layer.lines) == 16
    c = np.array([0.02, 0, 0])
    for line in layer.lines:
        assert np.linalg.norm(line[-1] - c) < np.linalg.norm(line[0] - c)   # ends at the charge
    for pos, d in layer.arrows:
        assert np.dot(d, c - pos) > 0


def test_plane_restricts_seeds_in_3d():
    s = System()
    s.add(Ring(0.1, Q=1 * nC))
    layer, _, _ = _layer(s, cut_plane=Z0)
    assert layer.lines and all(abs(line[0][2]) < 1e-9 for line in layer.lines)


@pytest.mark.parametrize("make,plane", [
    (lambda: problem_4()[0], None),
    (lambda: problem_4()[0], Z0),
    (lambda: _single(Ring(0.1, Q=1 * nC, normal=(1, 0, 1))), None),
    (lambda: _single(Disc(0.1, Q=1 * nC)), None),
    (lambda: _single(Strip(1 * nC, x=(-0.05, 0.05), y=0)), Z0),
], ids=["problem 4 3D", "problem 4 z=0", "ring", "disc", "strip z=0"])
def test_lines_follow_the_field(make, plane):
    s = make()
    layer, _, _ = _layer(s, plane=plane)
    assert layer.lines
    assert _max_angle(layer, s, plane) < 2.0


def _single(source):
    s = System()
    s.add(source)
    return s


def test_dipole_lines_go_from_plus_to_minus_or_the_edge():
    d = 0.1
    s = System()
    plus = s.add(PointCharge(1 * nC, at=(-d, 0, 0)))
    minus = s.add(PointCharge(-1 * nC, at=(d, 0, 0)))
    layer, sampler, region = _layer(s, plane=Z0)
    assert layer.traced_sign == 1 and len(layer.lines) == 12
    for line in layer.lines:
        assert np.linalg.norm(line[0] - plus.at.num) < 0.1 * region.size
        reach = sampler.d_min * 1.001 + 0.05 * region.size
        at_minus = np.linalg.norm(line[-1] - minus.at.num) <= reach
        at_edge = not region.contains(line[-1:], 0.0, Z0.in_plane)[0] or np.any(
            np.isclose(line[-1][:2], region.lo[:2], atol=0.03 * region.size)
            | np.isclose(line[-1][:2], region.hi[:2], atol=0.03 * region.size))
        assert at_minus or at_edge


@pytest.mark.parametrize("make", [
    lambda: problem_4()[0],
    # lines leave and return to the same body: its own body must stop them too
    lambda: _single(LineSegment((-0.1, 0, 0), (0.1, 0, 0), Q_prime=1 * nC * x / 0.1)),
    lambda: _single(Ring(0.1, Q_prime=1 * nC * cos(phi))),
], ids=["problem 4", "segment Q0*x/a", "ring cos phi"])
def test_no_line_comes_closer_than_d_min(make):
    s = make()
    layer, sampler, _ = _layer(s)
    assert layer.lines
    for line in layer.lines:
        assert sampler.body_distance(line).min() >= 0.999 * sampler.d_min


def test_arrowheads_follow_lines():
    s, _ = problem_4()
    layer, _, _ = _layer(s)
    assert len(layer.arrows) >= len(layer.lines)
    E = s.E(np.array([p for p, _ in layer.arrows]))
    assert np.all(angle_deg(np.array([d for _, d in layer.arrows]), E) < 5)


@pytest.mark.slow
def test_non_uniform_segment_lines_are_fast():
    s = System()
    s.add(LineSegment((-0.1, 0, 0), (0.1, 0, 0), Q_prime=1 * nC * x / 0.1))
    region = explicit_region(((-0.25, 0.25), (-0.25, 0.25), (-0.25, 0.25)))
    t = time.perf_counter()
    layer, _, _ = _layer(s, region=region)
    assert time.perf_counter() - t < 10
    assert layer.lines and _max_angle(layer, s) < 2.0


def test_problem_4_with_pc_units_runs():
    s = System()
    s.add(PointCharge(20 * pC, at=(0, 0, 0)))
    layer, _, _ = _layer(s)
    assert len(layer.lines) == 16


def test_off_plane_body_does_not_take_all_the_lines():
    # +Q is above the cross-section, −Q lies in it: the lines must start from −Q
    s = System()
    s.add(PointCharge(1 * nC, at=(0, 0, 0.08)))
    minus = s.add(PointCharge(-1 * nC, at=(0.15, 0, 0)))
    layer, sampler, _ = _layer(s, plane=Z0)
    assert layer.traced_sign == -1 and len(layer.lines) == 12
    for line in layer.lines:
        assert np.linalg.norm(line[-1] - minus.at.num) < 2 * sampler.d_min + 0.05
    # the same in a 3D view with seeds only in z = 0
    layer, _, _ = _layer(s, cut_plane=Z0)
    assert layer.traced_sign == -1 and layer.lines


@pytest.mark.parametrize("ring", [
    lambda: Ring(0.1, Q=1 * nC),
    lambda: Ring(0.1, Q=1 * nC, normal=(0, 0, 1)),
], ids=["ring", "ring explicit normal"])
def test_ring_cut_through_its_axis_has_lines_on_both_sides(ring):
    """A cross-section through the axis cuts a ring in two dots; lines start evenly around both
    (first-gallery, book problem 27), not only around one of them."""
    layer, _, _ = _layer(_single(ring()), plane=Plane(0, 0.0))           # x = 0
    starts = np.array([line[0] for line in layer.lines])
    left, right = np.sum(starts[:, 1] < 0), np.sum(starts[:, 1] > 0)
    assert left > 0 and right > 0
    assert abs(left - right) <= 1
    assert _max_angle(layer, _single(ring()), Plane(0, 0.0)) < 2.0


def test_half_cut_ring_seeds_only_its_charged_dot():
    """A ring with Q' = Q0 cos φ cut by x = 0 has opposite charges at y = ±a: positive lines
    start only at the positive dot."""
    layer, _, _ = _layer(_single(Ring(0.1, Q_prime=1 * nC * cos(phi), zero_direction=(0, 1, 0))),
                         plane=Plane(0, 0.0))
    starts = np.array([line[0] for line in layer.lines])
    near = lambda y: np.linalg.norm(starts - [0, y, 0], axis=1) < 0.03   # noqa: E731
    assert np.sum(near(0.1)) > 0 and np.sum(near(-0.1)) == 0
