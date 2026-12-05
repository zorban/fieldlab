"""Charge given by a function: total charge and numeric fields (tasks 7.1–7.4).

Every body is checked against the independent Coulomb integral in ``tests/reference.py`` with one
density that has a known result and one arbitrary density, plus the ``E = −∇V`` check.
"""

import math

import numpy as np
import pytest
import sympy

from fieldlab.coords import phi, r, s, theta, x
from fieldlab.errors import InvalidInputError, NotSupportedError
from fieldlab.physics.electrostatics.sources.arc import Arc
from fieldlab.physics.electrostatics.sources.ball import Ball
from fieldlab.physics.electrostatics.sources.disc import Disc
from fieldlab.physics.electrostatics.sources.line import InfiniteLine
from fieldlab.physics.electrostatics.sources.ring import Ring
from fieldlab.physics.electrostatics.sources.segment import LineSegment
from fieldlab.physics.electrostatics.sources.sphere import SphereSurface
from fieldlab.physics.electrostatics.sources.strip import Strip
from fieldlab.symbolic import Param, cos, sin
from tests import reference as ref
from tests.physics import helpers

EPS0 = helpers.EPS0
A = 0.05
Q0 = 2e-9


def _far_from(body, n, scale, seed, center=(0, 0, 0)):
    return helpers.random_points(n, scale, seed=seed, center=center,
                                 keep=lambda p: body.distance(p[None])[0] > 1e-2 * A)


# -- 7.1 total charge ------------------------------------------------------------------------------
def test_segment_linear_density_total_charge():
    q0, a = Param("Q0", Q0), Param("a", A)
    seg = LineSegment((0, 0, 0), (a, 0, 0), Q_prime=q0 * x / a)
    q = helpers.check_total_charge(seg, Q0 * A / 2)
    assert sympy.simplify(q.formula - q0.expr * a.expr / 2) == 0


def test_ball_linear_density_total_charge():
    rho0, a = Param("rho0", 1e-6), Param("a", A)
    q = helpers.check_total_charge(Ball(a, rho=rho0 * r / a), math.pi * 1e-6 * A**3)
    assert sympy.simplify(q.formula - sympy.pi * rho0.expr * a.expr**3) == 0
    assert str(q).startswith("Q = π·") and "ρ0" in str(q)


def test_sphere_cos_theta_total_charge_is_zero():
    q = SphereSurface(A, rho_s=1e-9 * cos(theta)).total_charge()
    assert float(q) == 0.0
    assert str(q) == "Q = 0 C"
    rho0 = Param("rho0", 1e-9)
    q = SphereSurface(A, rho_s=rho0 * cos(theta)).total_charge()
    assert float(q) == 0.0 and q.formula == 0


def test_lambda_density_is_numeric_only():
    ball = Ball(A, rho=lambda r: 3 * r**2)
    q = helpers.check_total_charge(ball, 4 * math.pi * 3 * A**5 / 5)
    assert q.formula is None and "no closed form" not in str(q)
    # with a Param elsewhere the result would have a formula, so the note is shown
    q = Ball(Param("a", A), rho=lambda r: 3 * r**2).total_charge()
    assert q.formula is None and "no closed form; numeric value only" in str(q)


@pytest.mark.parametrize("body,expected", [
    (Ring(A, Q_prime=Q0 * (1 + cos(phi))), Q0 * 2 * math.pi * A),
    (Arc(A, angles=(0, math.pi), Q_prime=lambda phi: Q0 * math.sin(phi)), 2 * Q0 * A),
    (Disc(A, rho_s=Q0 * r / A), Q0 * 2 * math.pi * A**2 / 3),
    (Disc(A, rho_s=Q0 * (1 + x / A)), Q0 * math.pi * A**2),
    (LineSegment((0, 0, 0), (0, 0, A), Q_prime=Q0 * s**2 / A**2), Q0 * A / 3),
    (SphereSurface(A, rho_s=Q0 * (2 + cos(phi) * sin(theta))), Q0 * 8 * math.pi * A**2),
])
def test_numeric_total_charges(body, expected):
    helpers.check_total_charge(body, expected)


def test_infinite_bodies_have_no_total_charge():
    for body in (InfiniteLine(Q0), Strip(Q0, x=(-A, A), y=0)):
        with pytest.raises(InvalidInputError, match="total charge is infinite"):
            body.total_charge()


# -- 7.2 segment, strip, ring, arc -----------------------------------------------------------------
def test_segment_linear_density_on_its_extension():
    seg = LineSegment((0, 0, 0), (A, 0, 0), Q_prime=Q0 * x / A)
    b = 2 * A
    k = 1 / (4 * math.pi * EPS0)
    V = k * Q0 / A * (-A - b * math.log(1 - A / b))
    E = k * Q0 / A * (A / (b - A) - math.log(b / (b - A)))
    P = np.array([[b, 0, 0]])
    assert seg.V_num(P, EPS0)[0] == pytest.approx(V, rel=1e-9)
    assert helpers.rel_err(seg.E_num(P, EPS0)[0], [E, 0, 0]) < 1e-9


@pytest.mark.parametrize("density,ref_density", [
    (Q0 * x / A, lambda x, **_: Q0 * x / A),
    (lambda s, z: Q0 * math.exp(-s / A) + 1e-9 * z / A, lambda s, z, **_: Q0 * math.exp(-s / A)
     + 1e-9 * z / A),
])
def test_segment_against_reference(density, ref_density):
    start, end = (0.01, -0.02, 0.0), (0.04, 0.03, 0.05)
    seg = LineSegment(start, end, Q_prime=density)
    pts = _far_from(seg, 5, 0.08, seed=3)
    helpers.check_reference(seg, lambda p: ref.segment(start, end, ref_density, p), pts)
    helpers.check_gradient(seg, pts[:2], 1e-6)


def test_ring_cos_phi_at_its_centre():
    ring = Ring(A, Q_prime=Q0 * cos(phi))
    P = np.zeros((1, 3))
    assert helpers.rel_err(ring.E_num(P, EPS0)[0], [-Q0 / (4 * EPS0 * A), 0, 0]) < 1e-9
    assert abs(ring.V_num(P, EPS0)[0]) < 1e-9 * Q0 / (4 * EPS0)


def test_arc_sin_phi_at_its_centre():
    arc = Arc(A, angles=(0, math.pi), Q_prime=Q0 * sin(phi))
    E = arc.E_num(np.zeros((1, 3)), EPS0)[0]
    assert helpers.rel_err(E, [0, -Q0 / (8 * EPS0 * A), 0]) < 1e-9


@pytest.mark.parametrize("make,angles,ref_density", [
    (lambda: Ring(A, Q_prime=Q0 * (1 + cos(phi) ** 2), normal=(1, 1, 0)), (0, 2 * math.pi),
     lambda phi, **_: Q0 * (1 + math.cos(phi) ** 2)),
    (lambda: Ring(A, Q_prime=lambda x, z: Q0 * (1 + x / A + z / A), normal=(0, 1, 1)),
     (0, 2 * math.pi), lambda x, z, **_: Q0 * (1 + x / A + z / A)),
    (lambda: Arc(A, angles=(-0.5, 2.0), Q_prime=Q0 * phi, normal=(0, 0, 1)), (-0.5, 2.0),
     lambda phi, **_: Q0 * phi),
    (lambda: Arc(A, angles=(0, 2 * math.pi), Q_prime=Q0 * sin(phi) ** 3), (0, 2 * math.pi),
     lambda phi, **_: Q0 * math.sin(phi) ** 3),
])
def test_ring_and_arc_against_reference(make, angles, ref_density):
    body = make()
    normal = tuple(body.frame.n)
    pts = _far_from(body, 4, 0.08, seed=5)

    def reference(p):
        return ref.arc(A, angles[0], angles[1], ref_density, p, normal=normal)

    helpers.check_reference(body, reference, pts)
    helpers.check_gradient(body, pts[:2], 1e-6)


@pytest.mark.parametrize("density,ref_density", [
    (Q0 * x / A, lambda u: Q0 * u / A),
    (lambda x: Q0 * (1 + math.cos(x / A)), lambda u: Q0 * (1 + math.cos(u / A))),
])
def test_strip_against_reference(density, ref_density):
    strip = Strip(density, x=(-A, A), y=-0.01)
    pts = np.array([[0.0, 0.02, 0.0], [0.03, -0.015, 0.4], [0.08, -0.01, 0.0], [-0.02, 0.0, 0.1]])
    ref_point = np.array([0.02, 0.3, 0.0])
    helpers.check_reference(
        strip,
        lambda p: ref.strip(ref_density, 0, (-A, A), 1, -0.01, p, ref_point),
        pts, ref_point=ref_point)
    helpers.check_gradient(strip, pts, 1e-6)


def test_odd_strip_density_has_no_field_normal_to_it_on_the_symmetry_plane():
    strip = Strip(Q0 * x / A, x=(-A, A), y=0)
    E = strip.E_num(np.array([[0.0, 0.02, 0.0]]), EPS0)[0]
    assert abs(E[1]) < 1e-9 * abs(E[0]) and E[0] < 0


# -- 7.3 disc and sphere surface -------------------------------------------------------------------
@pytest.mark.parametrize("density,ref_density", [
    (Q0 * r / A, lambda r, **_: Q0 * r / A),
    (Q0 * (1 + cos(phi)), lambda phi, **_: Q0 * (1 + math.cos(phi))),
    (lambda x, y: Q0 * (x + 2 * y) / A, lambda x, y, **_: Q0 * (x + 2 * y) / A),
])
def test_disc_against_reference(density, ref_density):
    disc = Disc(A, rho_s=density, normal=(0, 1, 1))
    normal = tuple(disc.frame.n)
    pts = np.array([[0.01, 0.02, -0.03], [0.0, 0.06, 0.0], [0.04, -0.01, 0.02]])
    helpers.check_reference(disc, lambda p: ref.disc(A, ref_density, p, normal=normal), pts)
    helpers.check_gradient(disc, pts[:1], 1e-6)


def test_disc_radial_density_on_the_axis():
    disc = Disc(A, rho_s=Q0 * r / A)
    h = 0.02
    # E_z = σ0 h/(2ε a)·[ln((a + √(a²+h²))/h) − a/√(a²+h²)]
    root = math.hypot(A, h)
    Ez = Q0 * h / (2 * EPS0 * A) * (math.log((A + root) / h) - A / root)
    assert helpers.rel_err(disc.E_num(np.array([[0, 0, h]]), EPS0)[0], [0, 0, Ez]) < 1e-9


def test_disc_potential_on_the_disc_itself():
    disc = Disc(A, rho_s=Q0 * r / A)
    # at the centre: V = 1/(4πε)·∫ σ0·r/a · 2πr dr / r = σ0·a/(4ε)
    assert disc.V_num(np.zeros((1, 3)), EPS0)[0] == pytest.approx(Q0 * A / (4 * EPS0), rel=1e-9)
    # elsewhere on the disc V is continuous across it
    on, above = np.array([[0.02, 0.0, 0.0]]), np.array([[0.02, 0.0, 1e-9]])
    assert disc.V_num(on, EPS0)[0] == pytest.approx(disc.V_num(above, EPS0)[0], rel=1e-6)


def test_sphere_cos_theta_inside_and_outside():
    sphere = SphereSurface(A, rho_s=Q0 * cos(theta))
    inside = np.array([[0.01, 0.02, -0.015], [0.0, 0.0, 0.0]])
    E_in = sphere.E_num(inside, EPS0)
    assert helpers.rel_err(E_in, np.tile([0, 0, -Q0 / (3 * EPS0)], (2, 1))) < 1e-9
    # outside: the field of a dipole p = (4π/3)·a³·ρ0 at the centre
    p = 4 * math.pi / 3 * A**3 * Q0
    P = np.array([[0.03, -0.04, 0.06]])
    R = np.linalg.norm(P[0])
    n = P[0] / R
    E_dip = 1 / (4 * math.pi * EPS0) * (3 * n * (p * n[2]) - np.array([0, 0, p])) / R**3
    assert helpers.rel_err(sphere.E_num(P, EPS0)[0], E_dip) < 1e-9


@pytest.mark.parametrize("density,ref_density", [
    (Q0 * cos(theta) ** 2, lambda theta, **_: Q0 * math.cos(theta) ** 2),
    (Q0 * (1 + sin(theta) * cos(phi)), lambda theta, phi, **_: Q0 * (1 + math.sin(theta)
                                                                     * math.cos(phi))),
])
def test_sphere_against_reference(density, ref_density):
    center, axis = (0.01, 0.0, -0.02), (1, 0, 1)
    sphere = SphereSurface(A, rho_s=density, center=center, axis=axis)
    pts = np.array([[0.02, 0.01, -0.01], [0.09, -0.03, 0.02]])

    def reference(p):
        return ref.sphere_surface(A, ref_density, p, center=center, axis=axis)

    helpers.check_reference(sphere, reference, pts)
    helpers.check_gradient(sphere, pts, 1e-6)


# -- 7.4 ball with rho(r) --------------------------------------------------------------------------
def test_ball_linear_density_field():
    rho0 = 1e-6
    ball = Ball(A, rho=rho0 * r / A)
    rr = np.array([0.0, 0.01, 0.03, A, 0.08])
    P = np.stack([np.zeros_like(rr), rr, np.zeros_like(rr)], axis=1)
    E = ball.E_num(P, EPS0)
    Q = math.pi * rho0 * A**3
    expected = np.where(rr <= A, rho0 * rr**2 / (4 * EPS0 * A),
                        Q / (4 * math.pi * EPS0 * np.maximum(rr, A) ** 2))
    assert np.allclose(E[:, 1], expected, rtol=1e-10, atol=0)
    assert np.all(E[:, [0, 2]] == 0)
    V = ball.V_num(P, EPS0)
    V_in = (rho0 * rr**3 / (4 * A) + rho0 / (3 * A) * (A**3 - rr**3)) / EPS0
    expected_V = np.where(rr <= A, V_in, Q / (4 * math.pi * EPS0 * np.maximum(rr, A)))
    assert np.allclose(V, expected_V, rtol=1e-10, atol=0)
    helpers.check_gradient(ball, P[[1, 2, 4]], 1e-6)  # not across the surface (kink in ρ)


@pytest.mark.slow
def test_ball_arbitrary_density_against_3d_reference():
    ball = Ball(A, rho=lambda r: 1e-6 * (1 + math.sin(10 * r / A) ** 2), center=(0.01, 0, 0))
    pts = np.array([[0.02, 0.015, -0.01], [0.04, 0.05, 0.03]])

    def reference(p):
        return ref.ball(A, lambda r, **_: 1e-6 * (1 + math.sin(10 * r / A) ** 2), p,
                        center=(0.01, 0, 0))

    helpers.check_reference(ball, reference, pts)


def test_ball_density_must_depend_only_on_r():
    with pytest.raises(NotSupportedError, match="may only depend on r"):
        Ball(A, rho=1e-6 * cos(theta))
    with pytest.raises(NotSupportedError, match="may only depend on r"):
        Ball(A, rho=lambda y: y)


def test_python_function_density_has_no_formula():
    ball = Ball(Param("a", A), rho=lambda r: 3 * r**2)
    p = sympy.Matrix([sympy.Rational(1, 100), 0, 0])
    eps = sympy.Symbol("eps", positive=True)
    assert ball.E_sym(p, eps, np.array([0.01, 0, 0])) is None
    assert ball.V_sym(p, eps, np.array([0.01, 0, 0])) is None
    assert ball.E_num(np.array([[0.01, 0, 0]]), EPS0)[0][0] > 0


def test_lambda_with_unknown_coordinate_lists_accepted():
    with pytest.raises(InvalidInputError, match="phi, x, y, z"):
        Ring(A, Q_prime=lambda theta: theta)
