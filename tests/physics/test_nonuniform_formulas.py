"""Formulas for densities given as expressions (task 7.5, design D17)."""

import math
import time

import numpy as np
import pytest
import sympy

from fieldlab import settings
from fieldlab.coords import phi, r, s, x
from fieldlab.physics.electrostatics import symint
from fieldlab.physics.electrostatics.sources.arc import Arc
from fieldlab.physics.electrostatics.sources.ball import Ball
from fieldlab.physics.electrostatics.sources.disc import Disc
from fieldlab.physics.electrostatics.sources.ring import Ring
from fieldlab.physics.electrostatics.sources.segment import LineSegment
from fieldlab.physics.electrostatics.sources.strip import Strip
from fieldlab.symbolic import EPS0 as EPS0_SYM
from fieldlab.symbolic import Param, Var, cos, sin
from fieldlab.units import deg
from tests.physics import helpers

A = 0.05


@pytest.fixture(autouse=True)
def generous_time_limit(monkeypatch):
    """Formula tests must not depend on how fast the worker starts on a busy machine."""
    monkeypatch.setattr(settings, "formula_time_limit", 60.0)


@pytest.fixture
def params():
    return Param("Q0", 2e-9), Param("a", A)


def test_ball_formula_is_rho0_r2_over_4_eps0_a():
    rho0, a, d = Param("rho0", 1e-6), Param("a", A), Param("d", 0.02)
    ball = Ball(a, rho=rho0 * r / a)
    p = sympy.Matrix([d.expr, 0, 0])
    E = ball.E_sym(p, EPS0_SYM, np.array([0.02, 0, 0]))
    expected = rho0.expr * d.expr**2 / (4 * EPS0_SYM * a.expr)
    assert sympy.simplify(E[0] - expected) == 0 and E[1] == E[2] == 0
    helpers.check_formula(ball, (0.02, 0, 0), point_sym=[d.expr, 0, 0], params=d.params)
    helpers.check_formula(ball, (0.03, 0.04, 0.06))  # outside


def test_ball_formula_with_a_var_is_piecewise():
    rho0, a = Param("rho0", 1e-6), Param("a", A)
    ball = Ball(a, rho=rho0 * (1 + r**2 / a**2))
    X = Var("x")
    E = ball.E_sym(sympy.Matrix([X.expr, 0, 0]), EPS0_SYM, None)
    assert isinstance(E[0], sympy.Piecewise)
    for value in (0.01, 0.08):
        helpers.check_formula(ball, (value, 0, 0), point_sym=[X.expr, 0, 0],
                              params={X.expr: value})


@pytest.mark.parametrize("point", [(0.02, 0.03, 0.0), (0.08, 0.0, 0.0), (-0.01, 0.01, 0.02)])
def test_segment_linear_density_formula_agrees(params, point):
    q0, a = params
    seg = LineSegment((0, 0, 0), (a, 0, 0), Q_prime=q0 * x / a)
    helpers.check_formula(seg, point)


def test_segment_formula_with_a_var(params):
    q0, a = params
    seg = LineSegment((0, -a, 0), (0, a, 0), Q_prime=q0 * (1 + s**2 / a**2))
    X = Var("x")
    E, V = helpers.check_formula(seg, (0.03, 0.0, 0.0), point_sym=[X.expr, 0, 0],
                                 params={X.expr: 0.03})
    assert X.expr in E.free_symbols and X.expr in V.free_symbols


def test_strip_formula_agrees(params):
    q0, a = params
    h = Param("h", 0.01)
    strip = Strip(q0 * (1 + x / a), x=(-a, a), y=-h)
    for point in [(0.0, 0.0, 0.0), (0.03, 0.02, 0.0), (-0.04, -0.03, 0.0)]:
        helpers.check_formula(strip, point)
    # in the strip's own plane, beside it (y = -h exactly, so w = 0 in the formula too)
    helpers.check_formula(strip, (0.08, -0.01, 0.0),
                          point_sym=[sympy.Rational(8, 100), -h.expr, 0])


@pytest.mark.parametrize("make", [
    lambda q0, a: Ring(a, Q_prime=q0 * (1 + cos(phi))),
    lambda q0, a: Arc(a, angles=(0, 90 * deg), Q_prime=q0 * sin(phi) ** 2),
    lambda q0, a: Disc(a, rho_s=q0 * (r / a + cos(phi))),
])
def test_on_axis_formulas_agree_and_off_axis_has_none(params, make):
    q0, a = params
    body = make(q0, a)
    helpers.check_formula(body, (0, 0, 0.03))
    helpers.check_formula(body, (0, 0, -0.02))
    off = sympy.Matrix([sympy.Rational(1, 100), 0, sympy.Rational(3, 100)])
    assert body.E_sym(off, EPS0_SYM, np.array([0.01, 0, 0.03])) is None


def test_total_charge_formulas(params):
    q0, a = params
    ring = Ring(a, Q_prime=q0 * (1 + cos(phi)))
    q = helpers.check_total_charge(ring, 2e-9 * 2 * math.pi * A)
    assert sympy.simplify(q.formula - 2 * sympy.pi * a.expr * q0.expr) == 0
    disc = Disc(a, rho_s=q0 * r / a)
    q = helpers.check_total_charge(disc, 2e-9 * 2 * math.pi * A**2 / 3)
    assert sympy.simplify(q.formula - 2 * sympy.pi * q0.expr * a.expr**2 / 3) == 0


def test_python_function_never_has_a_formula(params):
    _, a = params
    seg = LineSegment((0, 0, 0), (a, 0, 0), Q_prime=lambda x: 2e-9 * x / A)
    p = sympy.Matrix([sympy.Rational(1, 50), sympy.Rational(1, 50), 0])
    assert seg.E_sym(p, EPS0_SYM, np.array([0.02, 0.02, 0])) is None
    assert seg.V_sym(p, EPS0_SYM, np.array([0.02, 0.02, 0])) is None
    q = seg.total_charge()
    assert q.formula is None and "no closed form; numeric value only" in str(q)


def test_forced_timeout_gives_the_numeric_only_note(params, monkeypatch):
    q0, a = params
    seg = LineSegment((0, 0, 0), (a, 0, 0), Q_prime=q0 * x**3 / a**3)
    symint.clear_cache()
    monkeypatch.setattr(settings, "formula_time_limit", 0.01)
    start = time.monotonic()
    p = sympy.Matrix([sympy.Rational(1, 50), sympy.Rational(1, 50), 0])
    assert seg.E_sym(p, EPS0_SYM, np.array([0.02, 0.02, 0])) is None
    q = seg.total_charge()
    assert time.monotonic() - start < 2.0
    assert q.formula is None and "no closed form; numeric value only" in str(q)
    assert float(q) == pytest.approx(2e-9 * A / 4, rel=1e-9)
