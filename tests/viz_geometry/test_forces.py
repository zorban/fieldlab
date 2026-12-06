"""Force arrows (visual-layers spec "Forces"; design D8)."""

import numpy as np
import pytest

from fieldlab import PointCharge, Ring, System
from fieldlab.units import nC
from fieldlab.viz import style
from fieldlab.viz.geometry.forces import force_arrows
from fieldlab.viz.region import explicit_region

from .helpers import problem_4, sampler_for

REGION = explicit_region(((-1, 1), (-1, 1), (-1, 1)))


def test_force_on_q3_points_along_minus_y():
    s, q3 = problem_4()
    _, region = sampler_for(s)
    layer = force_arrows(s, [q3], region)
    (arrow,) = layer.arrows
    assert arrow.name == "Q3" and arrow.name_tex == "Q_{3}"
    assert np.allclose(arrow.start, q3.at.num)
    assert arrow.vector[1] < 0 and np.allclose(arrow.vector[[0, 2]], 0, atol=1e-12)
    assert np.linalg.norm(arrow.vector) == pytest.approx(style.FORCE_LENGTH * region.size)


def test_forces_in_proportion():
    s = System()
    a = s.add(PointCharge(1 * nC, at=(0, 0, 0)))
    b = s.add(PointCharge(1 * nC, at=(0.5, 0, 0)))
    c = s.add(PointCharge(2 * nC, at=(-0.5, 0, 0)))
    layer = force_arrows(s, [a, b, c], REGION)
    F = [np.linalg.norm(x.force) for x in layer.arrows]
    L = [np.linalg.norm(x.vector) for x in layer.arrows]
    assert np.allclose(np.array(L) / max(L), np.array(F) / max(F))


def test_components_only_where_nonzero():
    s = System()
    q = s.add(PointCharge(1 * nC, at=(0, 0, 0)))
    s.add(PointCharge(-1 * nC, at=(0.3, 0.4, 0)))      # force along (3, 4, 0)
    (arrow,) = force_arrows(s, [q], REGION, components=True).arrows
    assert [k for k, _ in arrow.components] == [0, 1]
    ratio = arrow.components[1][1][1] / arrow.components[0][1][0]
    assert ratio == pytest.approx(4 / 3)


def test_zero_force_at_centre_of_square():
    s = System()
    for x, y in [(1, 1), (1, -1), (-1, 1), (-1, -1)]:
        s.add(PointCharge(1 * nC, at=(0.3 * x, 0.3 * y, 0)))
    centre = s.add(PointCharge(1 * nC, at=(0, 0, 0)))
    (arrow,) = force_arrows(s, [centre], REGION).arrows
    assert arrow.zero and np.allclose(arrow.vector, 0)


def test_force_on_a_ring_starts_at_its_charge_centre():
    s = System()
    ring = s.add(Ring(0.1, Q=1 * nC, center=(0, 0, 0.2)))
    s.add(PointCharge(1 * nC, at=(0, 0, 0)))
    (arrow,) = force_arrows(s, [ring], REGION).arrows
    assert np.allclose(arrow.start, (0, 0, 0.2), atol=1e-12)
    assert arrow.vector[2] > 0
