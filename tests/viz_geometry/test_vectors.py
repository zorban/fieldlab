"""Field vectors (visual-layers spec "Field vectors"; design D5)."""

import numpy as np
import pytest

from fieldlab import Disc, LineSegment, System
from fieldlab.units import nC
from fieldlab.viz.geometry.vectors import (
    DEFAULT_DENSITY_3D,
    DEFAULT_DENSITY_SECTION,
    field_vectors,
    grid_points,
    log_scale,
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
