"""Formula results from a system (symbolic-results and electrostatic-system specs, task 8.5)."""

import numpy as np
import pytest
import sympy

from fieldlab import settings
from fieldlab.coords import x as x_coord
from fieldlab.physics.electrostatics.sources.arc import Arc
from fieldlab.physics.electrostatics.sources.ball import Ball
from fieldlab.physics.electrostatics.sources.disc import Disc
from fieldlab.physics.electrostatics.sources.line import InfiniteLine
from fieldlab.physics.electrostatics.sources.point import PointCharge
from fieldlab.physics.electrostatics.sources.ring import Ring
from fieldlab.physics.electrostatics.sources.segment import LineSegment
from fieldlab.physics.electrostatics.sources.sphere import SphereSurface
from fieldlab.physics.electrostatics.sources.strip import Strip
from fieldlab.physics.electrostatics.system import System
from fieldlab.results import NUMERIC_ONLY_NOTE
from fieldlab.symbolic import EPS0, Param, Var
from fieldlab.units import deg, m, nC


@pytest.fixture(autouse=True)
def generous_time_limit(monkeypatch):
    monkeypatch.setattr(settings, "formula_time_limit", 60.0)


def test_strip_formula():
    rho_s, a, h = Param("rho_s", 1 * nC / m**2), Param("a", 0.05), Param("h", 0.01)
    s = System()
    s.add(Strip(rho_s, x=(-a, a), y=0))
    E = s.E(at=(0, h, 0))
    expected = rho_s.expr / (sympy.pi * EPS0) * sympy.atan(a.expr / h.expr)
    assert sympy.simplify(E.formula[1] - expected) == 0
    assert E.formula[0] == 0 and E.formula[2] == 0
    assert "arctg(a/h)" in str(E) and "ρ_s" in str(E)
    assert E.formula_value()[1] == pytest.approx(E.value[1], rel=1e-9)


def test_point_charge_potential_prints_formula_and_number():
    Q, r = Param("Q", 1 * nC), Param("r", 1 * m)
    s = System()
    s.add(PointCharge(Q))
    V = s.V(at=(r, 0, 0))
    assert sympy.simplify(V.formula - Q.expr / (4 * sympy.pi * EPS0 * r.expr)) == 0
    assert str(V) == "V = Q/(4·π·ε₀·r) = 8.99e+00 V"
    assert V.latex().startswith(r"\frac{Q}")


def test_field_along_an_axis_with_a_var():
    Q = Param("Q", 1 * nC)
    x = Var("x")
    s = System()
    s.add(PointCharge(Q, at=(0, 0.02, 0)))
    E = s.E(at=(x, 0, 0))
    assert E.variables == ("x",) and E.formula is not None
    numeric = E(x=0.01)
    assert np.allclose(np.array(numeric), np.array(s.E(at=(0.01, 0, 0))), rtol=1e-14)
    values = E(x=np.array([0.01, 0.02, 0.03]))
    assert values.shape == (3, 3)
    assert np.allclose(values[2], np.array(s.E(at=(0.03, 0, 0))), rtol=1e-14)
    with pytest.raises(Exception, match=r"x.*result\(x=0.01\)"):
        float(E.x)
    assert E.x(x=0.01).value == pytest.approx(float(numeric.x))


def test_ball_formula_along_an_axis_is_piecewise():
    a, Q = Param("a", 0.05), Param("Q", 1 * nC)
    x = Var("x")
    s = System()
    s.add(Ball(a, Q=Q))
    Ex = s.E(at=(x, 0, 0)).formula[0]
    assert isinstance(Ex, sympy.Piecewise)
    assert len(Ex.args) == 2 and all(c != sympy.true for _, c in Ex.args)
    assert "for |x| ≤ a" in str(s.E(at=(x, 0, 0))) and "for |x| > a" in str(s.E(at=(x, 0, 0)))


def test_numeric_only_note_for_a_ring_off_its_axis():
    s = System()
    s.add(Ring(Param("a", 0.05), Q=1e-9))
    E = s.E(at=(0.01, 0, 0.02))
    assert E.formula is None and NUMERIC_ONLY_NOTE in str(E)
    assert E.formula is None and s.E(at=(0, 0, 0.02)).formula is not None


def test_no_params_no_formula_and_no_note():
    s = System()
    s.add(Ring(0.05, Q=1e-9))
    assert NUMERIC_ONLY_NOTE not in str(s.E(at=(0.01, 0, 0.02)))


def test_numeric_eps_r_appears_as_its_number():
    s = System(eps_r=4)
    s.add(PointCharge(Param("Q", 1e-9)))
    V = s.V(at=(1, 0, 0))
    assert sympy.simplify(V.formula - Param("Q", 1e-9).expr / (16 * sympy.pi * EPS0)) == 0


def test_force_formula_on_a_point_charge():
    q, a = Param("q", 1e-9), Param("a", 0.1)
    s = System()
    s.add(PointCharge(q, at=(-a, 0, 0)))
    target = s.add(PointCharge(q, at=(a, 0, 0)))
    F = s.force_on(target)
    expected = q.expr**2 / (16 * sympy.pi * EPS0 * a.expr**2)
    assert sympy.simplify(F.formula[0] - expected) == 0
    assert F.value[0] == pytest.approx(F.formula_value()[0], rel=1e-12)


def test_reference_formula_is_zero_at_the_reference():
    lam, r0 = Param("Q_prime", 1e-9), Param("r0", 0.5)
    s = System(reference=(r0, 0, 0))
    s.add(InfiniteLine(lam))
    assert sympy.simplify(s.V(at=(r0, 0, 0)).formula) == 0
    V = s.V(at=(0, Param("r", 0.1), 0))
    assert V.formula_value() == pytest.approx(float(V), rel=1e-9)


def test_voltage_formula():
    lam = Param("Q_prime", 1e-9)
    rA, rB = Param("r_A", 0.02), Param("r_B", 0.07)
    s = System()
    s.add(InfiniteLine(lam))
    U = s.voltage((rA, 0, 0), (rB, 0, 0))
    expected = lam.expr / (2 * sympy.pi * EPS0) * sympy.log(rB.expr / rA.expr)
    assert sympy.simplify(sympy.expand_log(U.formula - expected, force=True)) == 0


def _sources():
    a, Q = Param("a", 0.05), Param("Q", 2e-9)
    return [
        ("point", [PointCharge(Q, at=(a, 0, 0))], (0.01, 0.02, 0.03)),
        ("segment", [LineSegment((-a, 0, 0), (a, 0, 0), Q)], (0.01, 0.02, 0.03)),
        ("segment Q' ∝ x", [LineSegment((0, 0, 0), (a, 0, 0), Q_prime=Q / a * x_coord / a)],
         (0.01, 0.02, 0.03)),
        ("ring on axis", [Ring(a, Q)], (0, 0, 0.03)),
        ("arc on axis", [Arc(a, angles=(0, 120 * deg), Q=Q)], (0, 0, -0.03)),
        ("disc on axis", [Disc(a, Q)], (0, 0, 0.03)),
        ("sphere inside", [SphereSurface(a, Q)], (0.01, 0.02, 0.03)),
        ("sphere outside", [SphereSurface(a, Q)], (0.05, 0.02, 0.03)),
        ("ball", [Ball(a, Q)], (0.01, 0.02, 0.03)),
        ("strip", [Strip(Q, x=(-a, a), y=-a)], (0.01, 0.02, 0.03)),
        ("line", [InfiniteLine(Q, through=(0, a, 0))], (0.01, 0.02, 0.03)),
        ("many", [PointCharge(Q, at=(a, 0, 0)), Ring(a, Q, center=(0.01, 0.02, 0)),
                  Ball(a / 2, -Q, center=(0, 0.2, 0))], (0.01, 0.02, 0.03)),
    ]


@pytest.mark.parametrize("label,sources,point", _sources(), ids=[s[0] for s in _sources()])
def test_formula_and_number_agree(label, sources, point):
    s = System(reference=(0, 0, 1) if any(src.infinite for src in sources) else None)
    for src in sources:
        s.add(src)
    E = s.E(at=point)
    assert E.formula is not None, label
    assert np.allclose(E.formula_value(), E.value, rtol=1e-9, atol=1e-9 * np.linalg.norm(E.value))
    V = s.V(at=point)
    assert V.formula is not None, label
    assert V.formula_value() == pytest.approx(float(V), rel=1e-9)


def test_var_result_evaluates_where_the_formula_alone_is_not_enough():
    x = Var("x")
    s = System()
    s.add(Ring(Param("a", 0.05), Q=1e-9))
    E = s.E(at=(x, 0, 0.02))  # off the axis except at x = 0: no formula
    assert E.formula is None
    assert np.allclose(np.array(E(x=0.01)), np.array(s.E(at=(0.01, 0, 0.02))), rtol=1e-14)
    assert "evaluate it with E(x=...)" in str(E)

