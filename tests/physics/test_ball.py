"""Ball with uniform charge (charge-sources spec: Ball)."""

import math

import numpy as np
import pytest
import sympy

from fieldlab.physics.electrostatics.sources.ball import Ball
from fieldlab.printing import fstr
from fieldlab.symbolic import EPS0 as EPS0_SYM
from fieldlab.symbolic import Param, Var
from tests import reference as ref
from tests.physics import helpers

EPS0 = helpers.EPS0
A, Q = 0.05, 2e-9
K = 1 / (4 * math.pi * EPS0)


@pytest.mark.parametrize("r", [0.0, 0.02, 0.049])
def test_uniform_ball_inside(r):
    ball = Ball(A, Q=Q)
    u = np.array([0.0, 0.6, -0.8])
    P = (r * u)[None]
    E, V = ball.E_num(P, EPS0)[0], ball.V_num(P, EPS0)[0]
    if r:
        assert helpers.rel_err(E, K * Q * r / A**3 * u) < 1e-14
    else:
        assert np.allclose(E, 0)
    assert V == pytest.approx(K * Q * (3 * A**2 - r**2) / (2 * A**3), rel=1e-14)


def test_continuity_at_the_surface():
    ball = Ball(A, Q=Q)
    P = np.array([[A * (1 - 1e-12), 0, 0], [A, 0, 0], [A * (1 + 1e-12), 0, 0]])
    E, V = ball.E_num(P, EPS0), ball.V_num(P, EPS0)
    assert np.allclose(E[:, 0], K * Q / A**2, rtol=1e-10)
    assert np.allclose(V, K * Q / A, rtol=1e-10)
    ball.check_points(P, "E")  # no singular points


@pytest.mark.slow
def test_reference_against_the_3d_integral():
    ball = Ball(A, Q=Q, center=(0.01, 0, 0))
    rho = ball.density.value
    for p in (np.array([0.02, 0.01, -0.015]), np.array([0.05, 0.06, 0.04])):
        helpers.check_reference(
            ball, lambda q: ref.ball(A, ref.uniform(rho), q, center=(0.01, 0, 0), epsrel=1e-8),
            [p])


def test_gradient():
    ball = Ball(A, Q=Q)
    pts = helpers.random_points(6, 0.1, seed=23)
    helpers.check_gradient(ball, pts, h=1e-7)


def test_formulas_and_piecewise():
    a, q = Param("a", A), Param("Q", Q)
    ball = Ball(a, Q=q)
    helpers.check_formula(ball, (0.01, 0.02, 0))
    helpers.check_formula(ball, (0.1, 0, 0))
    x = Var("x")
    E = ball.E_sym(sympy.Matrix([x.expr, 0, 0]), EPS0_SYM)
    text = fstr(E[0])
    assert "for |x| ≤ a" in text and "for |x| > a" in text


def test_total_charge():
    helpers.check_total_charge(Ball(A, rho=1e-6), 1e-6 * 4 / 3 * math.pi * A**3)
