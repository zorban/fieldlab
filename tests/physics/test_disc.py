"""Disc (charge-sources spec: Disc)."""

import math

import numpy as np
import pytest
import sympy

from fieldlab.errors import SingularPointError
from fieldlab.physics.electrostatics.sources.disc import Disc
from fieldlab.symbolic import EPS0 as EPS0_SYM
from fieldlab.symbolic import Param
from tests import reference as ref
from tests.physics import helpers

EPS0 = helpers.EPS0
A, SIGMA = 0.05, 2e-9
K = 1 / (4 * math.pi * EPS0)


@pytest.mark.parametrize("z", [0.02, -0.02])
def test_field_on_the_axis(z):
    disc = Disc(A, rho_s=SIGMA)
    E = disc.E_num(np.array([[0, 0, z]]), EPS0)[0]
    Ez = SIGMA / (2 * EPS0) * (1 - abs(z) / math.hypot(z, A)) * math.copysign(1, z)
    assert E == pytest.approx([0, 0, Ez], rel=1e-12)


def test_potential_at_the_center():
    disc = Disc(A, rho_s=SIGMA)
    V = disc.V_num(np.array([[0.0, 0, 0]]), EPS0)[0]
    assert V == pytest.approx(SIGMA * A / (2 * EPS0), rel=1e-12)


@pytest.mark.parametrize("frac", [0.2, 0.6, 0.95])
def test_potential_on_the_surface_off_center(frac):
    """In its own plane a uniform disc has V(ρ) = σ·a·E(m = ρ²/a²)/(π·ε) for ρ < a (complete
    elliptic integral of the second kind), an exact result independent of the ring stacking."""
    from scipy.special import ellipe

    disc = Disc(A, rho_s=SIGMA)
    p = np.array([frac * A, 0.0, 0.0])
    disc.check_points(p[None], "V")  # allowed on the surface
    V = disc.V_num(p[None], EPS0)[0]
    assert V == pytest.approx(SIGMA * A * ellipe(frac**2) / (math.pi * EPS0), rel=1e-9)


def test_far_from_the_disc_is_a_point_charge():
    Q = 3e-9
    disc = Disc(A, Q=Q, normal=(1, 1, 0))
    d = 1000 * A
    for direction in ([0, 0, 1], [1, 1, 0], [0.3, -0.5, 0.8]):
        u = np.asarray(direction, float) / np.linalg.norm(direction)
        p = d * u
        E = disc.E_num(p[None], EPS0)[0]
        V = disc.V_num(p[None], EPS0)[0]
        assert helpers.rel_err(E, K * Q * u / d**2) < 1e-5
        assert V == pytest.approx(K * Q / d, rel=1e-5)


def _disc_ref(disc, normal=(0, 0, 1)):
    return lambda p: ref.disc(disc.a, ref.uniform(disc.density.value), p,
                              center=disc.center.num, normal=normal)


def test_off_axis_reference_and_gradient():
    disc = Disc(A, rho_s=SIGMA)
    pts = helpers.random_points(6, 0.08, seed=11,
                                keep=lambda p: disc.distance(p[None])[0] > 1e-3 * A)
    helpers.check_reference(disc, _disc_ref(disc), pts)
    helpers.check_gradient(disc, pts, h=1e-7)


@pytest.mark.parametrize("p", [(0.03, 0, 5e-5), (0.05, 0, 1e-4), (0.07, 0.01, 0), (1e-7, 0, 0.01)])
def test_hard_points(p):
    """Just above the surface, just off the rim, in the plane outside, and next to the axis."""
    disc = Disc(A, rho_s=SIGMA)
    helpers.check_reference(disc, _disc_ref(disc), [np.array(p, float)])


def test_field_on_the_surface_raises():
    disc = Disc(A, rho_s=SIGMA)
    with pytest.raises(SingularPointError, match="just above or below"):
        disc.check_points(np.array([[0.01, 0.02, 0.0]]), "E")
    disc.check_points(np.array([[0.06, 0.0, 0.0]]), "E")  # in the plane, outside: fine


def test_formula_on_axis_only():
    a, s = Param("a", A), Param("rho_s", SIGMA)
    disc = Disc(a, rho_s=s)
    helpers.check_formula(disc, (0, 0, 0.02))
    helpers.check_formula(disc, (0, 0, -0.03))
    assert disc.E_sym(sympy.Matrix([0.01, 0, 0.02]), EPS0_SYM) is None


def test_total_charge():
    helpers.check_total_charge(Disc(A, rho_s=SIGMA), SIGMA * math.pi * A**2)
