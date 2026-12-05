"""Ring (charge-sources spec: Ring)."""

import math

import numpy as np
import pytest
import sympy

from fieldlab.errors import InvalidInputError, SingularPointError
from fieldlab.physics.electrostatics.sources.ring import Ring
from fieldlab.symbolic import EPS0 as EPS0_SYM
from fieldlab.symbolic import Param
from tests import reference as ref
from tests.physics import helpers

EPS0 = helpers.EPS0
A, Q = 0.05, 1e-9
K = 1 / (4 * math.pi * EPS0)


def test_total_charge_gives_line_density():
    ring = Ring(A, Q=Q)
    assert ring.density.value == pytest.approx(Q / (2 * math.pi * A))
    helpers.check_total_charge(ring, Q)


def test_field_on_the_axis():
    ring = Ring(A, Q=Q)
    z = 0.03
    E = ring.E_num(np.array([[0, 0, z]]), EPS0)[0]
    assert E == pytest.approx([0, 0, K * Q * z / (A**2 + z**2) ** 1.5], rel=1e-12)


def test_field_at_the_center():
    ring = Ring(A, Q=Q)
    E = ring.E_num(np.array([[0.0, 0, 0]]), EPS0)[0]
    assert np.allclose(E, 0, atol=1e-20)
    assert ring.V_num(np.array([[0.0, 0, 0]]), EPS0)[0] == pytest.approx(K * Q / A, rel=1e-12)


def _ring_ref(ring, normal=(0, 0, 1), zero=None):
    lam = ring.density.value
    return lambda p: ref.ring(ring.a, ref.uniform(lam), p, center=ring.center.num,
                              normal=normal, zero_direction=zero)


def test_off_axis_reference_and_gradient():
    ring = Ring(A, Q=Q)
    pts = helpers.random_points(10, 0.1, seed=2,
                                keep=lambda p: ring.distance(p[None])[0] > 1e-3 * A)
    helpers.check_reference(ring, _ring_ref(ring), pts)
    helpers.check_gradient(ring, pts, h=1e-8)


@pytest.mark.parametrize("rho", [1e-9, 1e-6, 3e-6, 1e-4, 0.0499, 0.0501])
@pytest.mark.parametrize("z", [0.0, 1e-4, 0.02])
def test_near_the_axis_and_near_the_ring(rho, z):
    ring = Ring(A, Q=Q)
    p = np.array([rho, 0.0, z])
    if ring.distance(p[None])[0] < 1e-3 * A:
        pytest.skip("too close to the ring for the accuracy requirement")
    helpers.check_reference(ring, _ring_ref(ring), [p])


def test_arbitrary_normal_and_center():
    normal = (1.0, -2.0, 0.5)
    ring = Ring(A, Q=-2e-9, center=(0.01, 0.02, -0.03), normal=normal)
    pts = helpers.random_points(6, 0.1, seed=4, center=ring.center.num,
                                keep=lambda p: ring.distance(p[None])[0] > 1e-3 * A)
    helpers.check_reference(ring, _ring_ref(ring, normal), pts)


def test_many_points_equal_single_points():
    ring = Ring(A, Q=Q, normal=(0, 1, 1))
    pts = helpers.random_points(5, 0.1, seed=9)
    many = ring.E_num(pts, EPS0)
    for i, p in enumerate(pts):
        assert np.array_equal(ring.E_num(p[None], EPS0)[0], many[i])


def test_formula_on_axis_only():
    a, q = Param("a", A), Param("Q", Q)
    ring = Ring(a, Q=q)
    E_f, _ = helpers.check_formula(ring, (0, 0, 0.02))
    assert E_f[0] == 0 and E_f[1] == 0
    assert ring.E_sym(sympy.Matrix([0.01, 0, 0.02]), EPS0_SYM) is None
    assert ring.V_sym(sympy.Matrix([0.01, 0, 0.02]), EPS0_SYM) is None


def test_errors():
    with pytest.raises(InvalidInputError, match="radius"):
        Ring(0, Q=Q)
    with pytest.raises(InvalidInputError, match="radius"):
        Ring(-1, Q=Q)
    ring = Ring(A, Q=Q)
    with pytest.raises(SingularPointError):
        ring.check_points(np.array([[0, A, 0]]), "E")
    with pytest.raises(SingularPointError):
        ring.check_points(np.array([[0, -A, 0]]), "V")
