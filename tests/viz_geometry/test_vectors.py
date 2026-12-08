"""Field vectors (visual-layers spec "Field vectors"; design D5; longer-point-arrows D1, D2)."""

import numpy as np
import pytest

from fieldlab import Arc, Disc, LineSegment, PointCharge, System
from fieldlab.units import cm, deg, nC
from fieldlab.viz import style
from fieldlab.viz.geometry.vectors import (
    DEFAULT_DENSITY_3D,
    DEFAULT_DENSITY_SECTION,
    field_vectors,
    grid_points,
    log_scale,
    ratio_scale,
)
from fieldlab.viz.region import Plane, explicit_region

from .helpers import A, angle_deg, problem_4, sampler_for


def test_directions_agree_with_system_E():
    s, _ = problem_4()
    sampler, region = sampler_for(s)
    layer = field_vectors(sampler, region)
    assert len(layer.starts) > 100
    assert np.all(angle_deg(layer.directions, s.E(layer.starts)) < 1.0)


def test_disc_off_axis_direction_and_strength():
    s = System()
    s.add(Disc(0.1, Q=1 * nC, normal=(0, 1, 1)))
    sampler, region = sampler_for(s)
    layer = field_vectors(sampler, region)
    E = s.E(layer.starts)
    assert np.all(angle_deg(layer.directions, E) < 1.0)
    assert np.allclose(layer.strength, np.linalg.norm(E, axis=1), rtol=1e-3)


def test_log_lengths_increase_in_equal_steps():
    mag = np.array([1.0, 10, 100, 1000, 1e4, 1e5])   # 10, 100, 1000 are inside the clip range
    lengths, _ = log_scale(mag, 0.25, 0.8)
    l10, l100, l1000 = lengths[1:4]
    assert l10 < l100 < l1000
    assert l100 - l10 == pytest.approx(l1000 - l100)
    assert lengths.min() >= 0.25 and lengths.max() <= 0.8


def test_grid_point_on_a_segment_is_dropped():
    s = System()
    s.add(LineSegment((-0.5, 0, 0), (0.5, 0, 0), Q=1 * nC))
    region = explicit_region(((-0.5, 0.5), (-0.5, 0.5), (-0.5, 0.5)))
    sampler, _ = sampler_for(s, region)
    P, _ = grid_points(region, 5)          # the centre row (y = z = 0) lies on the segment
    assert np.any(np.all(np.abs(P[:, 1:]) < 1e-12, axis=1))
    layer = field_vectors(sampler, region, density=5)       # no error
    assert len(layer.starts) == 5**3 - 5
    assert np.all(sampler.singular_distance(layer.starts) >= sampler.d_min)


def test_arrow_at_a_named_point():
    s, _ = problem_4()
    sampler, region = sampler_for(s)
    layer = field_vectors(sampler, region, at=np.array([[0, A, 0]]), exact_E=s.E)
    assert len(layer.starts) == 1 and np.allclose(layer.starts[0], (0, A, 0))
    assert angle_deg(layer.directions[0], s.E(np.array([[0, A, 0]]))[0]) < 1e-6


def test_default_grids():
    s, _ = problem_4()
    sampler, region = sampler_for(s)
    assert len(field_vectors(sampler, region).starts) == DEFAULT_DENSITY_3D**3
    plane = Plane(2, 0.0)
    layer = field_vectors(sampler, region, plane=plane)
    assert len(layer.starts) == DEFAULT_DENSITY_SECTION**2
    assert np.allclose(layer.starts[:, 2], 0) and np.allclose(layer.directions[:, 2], 0)
    assert layer.out_of_plane < 1e-12


# -- arrows at given points (longer-point-arrows D1, D2) -------------------------------------------

def _at_layer(system, points):
    sampler, region = sampler_for(system)
    layer = field_vectors(sampler, region, at=np.array(points, dtype=float), exact_E=system.E)
    return layer, region


def test_single_point_arrow_has_full_length():
    s, _ = problem_4()
    layer, region = _at_layer(s, [[0, A, 0]])
    assert layer.lengths[0] == pytest.approx(0.15 * region.size)
    assert layer.t[0] == 1.0


def test_points_of_similar_strength_problem_28():
    a = 10 * cm
    s = System(medium="air")
    s.add(Arc(a, (180 * deg, 360 * deg), Q=1 * nC, name="Q"))
    layer, region = _at_layer(s, [[0, 0, 0], [0, 0, a]])
    ratio = layer.strength[0] / layer.strength[1]
    assert ratio == pytest.approx(1.52, abs=0.01)
    assert layer.lengths[0] == pytest.approx(0.15 * region.size)
    assert 0.85 < layer.lengths[1] / layer.lengths[0] < 0.88
    assert layer.t[0] == 1.0 and 0.8 < layer.t[1] < 0.85


def test_much_weaker_point_gets_a_quarter():
    s = System()
    s.add(PointCharge(1 * nC, name="Q"))
    layer, _ = _at_layer(s, [[0.01, 0, 0], [0.1, 0, 0]])     # |E| differs by 100
    assert layer.lengths[1] / layer.lengths[0] == pytest.approx(0.25)
    assert layer.t[1] == 0.0


def test_ratio_lengths_step_equally_where_not_clipped():
    mag = np.array([1e4, 1000, 100, 10])
    lengths, t = ratio_scale(mag, 1.0)
    assert lengths[0] == 1.0 and t[0] == 1.0
    style_min = style.POINT_ARROW_MIN_RATIO
    assert np.allclose(lengths[2:], style_min)          # two and three decades weaker: clipped
    mag = np.array([1000.0, 10 ** 2.8, 10 ** 2.6, 10 ** 2.4])   # within one decade
    lengths, _ = ratio_scale(mag, 1.0)
    steps = -np.diff(lengths)
    assert np.all(steps > 0) and np.allclose(steps, steps[0])


def test_tip_length_only_for_arrows_at_points():
    s, _ = problem_4()
    sampler, region = sampler_for(s)
    assert field_vectors(sampler, region).tip_length is None
    layer, region = _at_layer(s, [[0, A, 0]])
    assert layer.tip_length == pytest.approx(0.08 * region.size)


@pytest.mark.parametrize(("kw", "length_sum", "t_sum"), [
    ({}, 8.631306931406218, 82.89455100852203),
    ({"plane": Plane(2, 0.0)}, 4.92704265313821, 84.35767625523519),
    ({"density": 4}, 3.8079138350278052, 24.166627063325947),
])
def test_grid_arrows_unchanged(kw, length_sum, t_sum):
    """Sums recorded with the code before longer-point-arrows: grid arrows must not change."""
    s, _ = problem_4()
    sampler, region = sampler_for(s)
    layer = field_vectors(sampler, region, **kw)
    assert layer.lengths.sum() == pytest.approx(length_sum, rel=1e-9)
    assert layer.t.sum() == pytest.approx(t_sum, rel=1e-9)
