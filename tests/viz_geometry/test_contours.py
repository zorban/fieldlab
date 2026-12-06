"""Equipotentials (visual-layers spec "Equipotentials"; design D7)."""

import time

import numpy as np
import pytest

from fieldlab import InfiniteLine, LineSegment, PointCharge, System
from fieldlab.coords import x
from fieldlab.units import nC
from fieldlab.viz.geometry.contours import auto_levels, equipotentials, nice_step
from fieldlab.viz.region import Plane, explicit_region

from .helpers import problem_4, sampler_for

Z0 = Plane(2, 0.0)


def test_lines_lie_on_their_levels():
    s, _ = problem_4()
    sampler, region = sampler_for(s)
    layer = equipotentials(sampler, region, Z0)
    assert len(layer.levels) >= 5 and layer.lines
    span = max(layer.levels) - min(layer.levels)
    total = bad = 0
    for (level, pts), ok in zip(layer.lines, layer.converged, strict=True):
        total += len(pts)
        bad += int((~ok).sum())
        V = s.V(pts[ok])
        assert np.all(np.abs(V - level) <= 1e-3 * span)
    assert bad < 0.01 * total


def test_dipole_zero_line_on_the_y_axis():
    s = System()
    s.add(PointCharge(1 * nC, at=(-0.1, 0, 0)))
    s.add(PointCharge(-1 * nC, at=(0.1, 0, 0)))
    sampler, region = sampler_for(s)
    layer = equipotentials(sampler, region, Z0)
    assert 0.0 in layer.levels
    zero = [pts for level, pts in layer.lines if level == 0.0]
    assert zero and all(np.allclose(pts[:, 0], 0, atol=1e-6) for pts in zero)


def test_automatic_levels():
    assert nice_step(0.3) == pytest.approx(0.25) and nice_step(7) == pytest.approx(5)
    levels = auto_levels(np.linspace(-10, 30, 1000), 12)
    assert 0.0 in levels and np.allclose(np.diff(levels), levels[1] - levels[0])


def test_labels_text():
    s, _ = problem_4()
    sampler, region = sampler_for(s)
    layer = equipotentials(sampler, region, Z0, levels=[-1.0, 0.5], labels=True)
    assert {text for _, text in layer.labels} <= {"−1 V", "500 mV"}
    assert layer.labels


def test_infinite_line_without_reference_draws_shapes():
    s = System()
    s.add(InfiniteLine(1 * nC, through=(0, 0, 0)))
    sampler, region = sampler_for(s)
    layer = equipotentials(sampler, region, Z0, referenced=False)
    assert layer.lines
    # circles around the line
    for _, pts in layer.lines:
        r = np.linalg.norm(pts[:, :2], axis=1)
        assert np.ptp(r) < 1e-3 * r.mean()


@pytest.mark.slow
def test_non_uniform_segment_equipotentials_are_fast():
    s = System()
    s.add(LineSegment((-0.1, 0, 0), (0.1, 0, 0), Q_prime=1 * nC * x / 0.1))
    region = explicit_region(((-0.25, 0.25), (-0.25, 0.25), (-0.25, 0.25)))
    sampler, _ = sampler_for(s, region)
    t = time.perf_counter()
    layer = equipotentials(sampler, region, Plane(1, 0.02))
    assert time.perf_counter() - t < 10 and layer.lines


def test_labels_of_nested_lines_do_not_stack():
    # circles around one charge: every vertex is equally far from it, so the labels must be
    # spread out instead of all landing on the same side
    s = System()
    s.add(PointCharge(1 * nC, at=(0, 0, 0)))
    sampler, region = sampler_for(s)
    layer = equipotentials(sampler, region, Z0, labels=True)
    pos = np.array([p for p, _ in layer.labels])
    assert len(pos) >= 4
    gaps = np.linalg.norm(pos[:, None] - pos[None], axis=2) + np.eye(len(pos)) * region.size
    assert gaps.min() > 0.05 * region.size
    assert np.all(region.contains(pos, axes=Z0.in_plane))


def test_labels_keep_away_from_body_names():
    s = System()
    s.add(PointCharge(1 * nC, at=(0, 0, 0)))
    sampler, region = sampler_for(s)
    name_at = np.array([0.0, 0.05 * region.size, 0.0])
    layer = equipotentials(sampler, region, Z0, labels=True, avoid=[name_at])
    pos = np.array([p for p, _ in layer.labels])
    assert np.min(np.linalg.norm(pos - name_at, axis=1)) > 0.05 * region.size
