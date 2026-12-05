"""System.E, V, voltage and force_on (electrostatic-system spec, tasks 8.2–8.4)."""

import math

import numpy as np
import pytest

from fieldlab.coords import x
from fieldlab.errors import (
    InvalidInputError,
    NotSupportedError,
    ReferenceRequiredError,
    SingularPointError,
)
from fieldlab.physics.electrostatics.sources.ball import Ball
from fieldlab.physics.electrostatics.sources.line import InfiniteLine
from fieldlab.physics.electrostatics.sources.point import PointCharge
from fieldlab.physics.electrostatics.sources.ring import Ring
from fieldlab.physics.electrostatics.sources.segment import LineSegment
from fieldlab.physics.electrostatics.sources.sphere import SphereSurface
from fieldlab.physics.electrostatics.sources.strip import Strip
from fieldlab.physics.electrostatics.system import System
from fieldlab.results import ScalarResult, VectorResult
from fieldlab.units import m, pC
from tests import reference as ref
from tests.physics import helpers

EPS0 = helpers.EPS0
K = 1 / (4 * math.pi * EPS0)


# -- 8.2 E and V -----------------------------------------------------------------------------------
def test_superposition_of_two_point_charges():
    s = System()
    q1 = s.add(PointCharge(1e-9, at=(-0.1, 0, 0)))
    q2 = s.add(PointCharge(-2e-9, at=(0.1, 0, 0)))
    P = np.array([[0.02, 0.05, -0.01]])
    E = s.E(at=tuple(P[0]))
    assert isinstance(E, VectorResult) and E.name == "E" and E.unit == "V/m"
    assert helpers.rel_err(E, q1.E_num(P, EPS0)[0] + q2.E_num(P, EPS0)[0]) < 1e-14
    V = s.V(at=tuple(P[0]))
    assert isinstance(V, ScalarResult) and V.unit == "V"
    assert float(V) == pytest.approx(q1.V_num(P, EPS0)[0] + q2.V_num(P, EPS0)[0], rel=1e-14)
    assert E.formula is None and "no closed form" not in str(E)


def test_empty_system():
    s = System()
    assert np.array_equal(np.array(s.E(at=(1, 2, 3))), np.zeros(3))
    assert float(s.V(at=(1, 2, 3))) == 0.0
    assert str(s.E(at=(1, 2, 3))) == "E = (0, 0, 0) V/m"


def test_arrays_of_points_give_arrays():
    s = System()
    s.add(PointCharge(1e-9))
    P = np.array([[0.1, 0, 0], [0, 0.2, 0], [0, 0, -0.5]])
    E, V = s.E(at=P), s.V(at=P)
    assert isinstance(E, np.ndarray) and E.shape == (3, 3)
    assert isinstance(V, np.ndarray) and V.shape == (3,)
    assert np.allclose(V, K * 1e-9 / np.array([0.1, 0.2, 0.5]), rtol=1e-14)
    with pytest.raises(InvalidInputError, match=r"shape \(N, 3\)"):
        s.E(at=np.zeros((2, 2)))


def test_potential_of_finite_sources_is_zero_at_infinity():
    s = System()
    s.add(PointCharge(1e-9))
    assert float(s.V(at=(0.3, 0, 0.4))) == pytest.approx(K * 1e-9 / 0.5, rel=1e-14)


def test_singular_point_raises():
    s = System()
    s.add(PointCharge(1e-9, at=(0.1, 0, 0), name="Qa"))
    with pytest.raises(SingularPointError, match="Qa"):
        s.E(at=(0.1, 0, 0))


def test_infinite_source_needs_a_reference():
    s = System()
    s.add(Strip(1e-9, x=(-0.05, 0.05), y=0))
    with pytest.raises(ReferenceRequiredError) as info:
        s.V(at=(0, 0.1, 0))
    assert "System(reference=" in str(info.value) and "System.voltage(A, B)" in str(info.value)


def test_reference_point_and_precedence():
    line = InfiniteLine(1e-9)
    s = System(reference=(1, 0, 0))
    s.add(line)
    assert float(s.V(at=(1, 0, 0))) == 0.0
    assert float(s.V(at=(0, 2, 0))) == pytest.approx(-1e-9 / (2 * math.pi * EPS0) * math.log(2),
                                                     rel=1e-12)
    # the argument wins over the system's reference
    assert float(s.V(at=(0, 2, 0), reference=(0, 2, 0))) == 0.0
    r0, r = 0.5, 0.1
    v = float(s.V(at=(r, 0, 0), reference=(0, r0, 0)))
    assert v == pytest.approx(1e-9 / (2 * math.pi * EPS0) * math.log(r0 / r), rel=1e-12)


def test_reference_on_a_body_raises():
    s = System(reference=(0, 0, 0))
    s.add(InfiniteLine(1e-9))
    with pytest.raises(SingularPointError):
        s.V(at=(1, 0, 0))


# -- 8.3 voltage -----------------------------------------------------------------------------------
def test_voltage_near_an_infinite_line():
    s = System()
    s.add(InfiniteLine(2e-9, direction=(0, 1, 1)))
    rA, rB = 0.02, 0.07
    U = s.voltage((rA, 0, 0), (rB, 0, 0))
    assert U.name == "U" and U.unit == "V"
    assert float(U) == pytest.approx(2e-9 / (2 * math.pi * EPS0) * math.log(rB / rA), rel=1e-9)


def test_voltage_is_antisymmetric():
    s = System()
    s.add(Ring(0.05, Q=1e-9))
    A, B = (0.01, 0.02, 0.03), (-0.04, 0.0, 0.1)
    assert float(s.voltage(A, B)) == -float(s.voltage(B, A))
    assert float(s.voltage(A, B)) == pytest.approx(float(s.V(at=A)) - float(s.V(at=B)),
                                                   rel=1e-12)


# -- 8.4 forces ------------------------------------------------------------------------------------
def test_book_problem_4_chapter_1():
    a = 0.2 * m
    s = System()
    s.add(PointCharge(20 * pC, at=(-a, 0, 0), name="Q1"))
    s.add(PointCharge(20 * pC, at=(a, 0, 0), name="Q2"))
    q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * a, 0), name="Q3"))
    F = s.force_on(q3)
    assert str(F) == "F = (0, -8.04e-11, 0) N"
    assert F.y.unit == "N" and float(F.magnitude) == pytest.approx(8.04e-11, rel=1e-3)


def test_newtons_third_law_point_charge_and_ring():
    s = System()
    q = s.add(PointCharge(3e-9, at=(0.02, 0.01, 0.04)))
    ring = s.add(Ring(0.05, Q_prime=2e-9, normal=(0, 1, 1)))
    F_q, F_ring = np.array(s.force_on(q)), np.array(s.force_on(ring))
    assert helpers.rel_err(F_ring, -F_q) < 1e-6


def test_force_on_a_ball_from_a_point_charge():
    Qb, Q, d = 4e-9, -1e-9, 0.12
    s = System()
    ball = s.add(Ball(0.05, Q=Qb))
    s.add(PointCharge(Q, at=(0, d, 0)))
    F = np.array(s.force_on(ball))
    assert helpers.rel_err(F, [0, -K * Qb * Q / d**2, 0]) < 1e-6


def test_force_on_a_sphere_surface():
    s = System()
    sphere = s.add(SphereSurface(0.05, Q=2e-9, center=(0.01, 0, 0)))
    s.add(PointCharge(1e-9, at=(0.01, 0, 0.2)))
    F = np.array(s.force_on(sphere))
    assert helpers.rel_err(F, [0, 0, -K * 2e-18 / 0.2**2]) < 1e-6


def test_force_on_a_non_uniform_segment():
    start, end = (0.0, 0.0, 0.0), (0.05, 0.0, 0.0)
    s = System()
    seg = s.add(LineSegment(start, end, Q_prime=2e-9 * x / 0.05))
    q, P = 1e-9, np.array([0.02, 0.03, 0.01])
    s.add(PointCharge(q, at=tuple(P)))
    E_ref, _ = ref.segment(start, end, lambda x, **_: 2e-9 * x / 0.05, P)
    F = np.array(s.force_on(seg))
    assert helpers.rel_err(F, -q * E_ref) < 1e-6
    assert s.force_on(seg).formula is None


def test_force_errors():
    s = System()
    line = s.add(InfiniteLine(1e-9))
    with pytest.raises(NotSupportedError, match="not supported yet"):
        s.force_on(line)
    with pytest.raises(InvalidInputError, match="not in this system"):
        s.force_on(PointCharge(1e-9))
