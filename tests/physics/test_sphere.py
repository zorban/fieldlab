"""SphereSurface with uniform charge (charge-sources spec: Sphere surface)."""

import math

import numpy as np
import pytest
import sympy

from fieldlab.errors import SingularPointError
from fieldlab.physics.electrostatics.sources.sphere import SphereSurface
from fieldlab.printing import fstr
from fieldlab.symbolic import EPS0 as EPS0_SYM
from fieldlab.symbolic import Param, Var
from tests import reference as ref
from tests.physics import helpers

EPS0 = helpers.EPS0
A, Q = 0.05, 2e-9
K = 1 / (4 * math.pi * EPS0)


@pytest.mark.parametrize("r", [0.0, 0.01, 0.049, 0.051, 0.3])
def test_uniform_sphere(r):
    sphere = SphereSurface(A, Q=Q, center=(0.01, 0.02, 0.03))
    u = np.array([0.6, 0.0, 0.8])
    P = (sphere.center.num + r * u)[None]
    E, V = sphere.E_num(P, EPS0)[0], sphere.V_num(P, EPS0)[0]
    if r < A:
        assert np.allclose(E, 0) and V == pytest.approx(K * Q / A, rel=1e-14)
    else:
        assert helpers.rel_err(E, K * Q * u / r**2) < 1e-14
        assert V == pytest.approx(K * Q / r, rel=1e-14)


def test_reference_and_gradient():
    sphere = SphereSurface(A, Q=Q)
    pts = helpers.random_points(4, 0.1, seed=21,
                                keep=lambda p: sphere.distance(p[None])[0] > 1e-2 * A)
    sigma = sphere.density.value
    helpers.check_reference(sphere, lambda p: ref.sphere_surface(A, ref.uniform(sigma), p), pts)
    helpers.check_gradient(sphere, pts, h=1e-7)


def test_potential_on_the_surface_and_field_errors():
    sphere = SphereSurface(A, Q=Q)
    P = np.array([[0, A, 0]])
    sphere.check_points(P, "V")
    assert sphere.V_num(P, EPS0)[0] == pytest.approx(K * Q / A)
    with pytest.raises(SingularPointError, match="just inside or just outside"):
        sphere.check_points(P, "E")


def test_formula_picks_the_region():
    a, q = Param("a", A), Param("Q", Q)
    sphere = SphereSurface(a, Q=q)
    E_in, _ = helpers.check_formula(sphere, (0.01, 0, 0))
    assert E_in == sympy.zeros(3, 1)
    _, V_out = helpers.check_formula(sphere, (0.2, 0.1, 0))
    assert not isinstance(V_out, sympy.Piecewise)


def test_piecewise_formula_with_a_var():
    a, q = Param("a", A), Param("Q", Q)
    sphere = SphereSurface(a, Q=q)
    x = Var("x")
    p = sympy.Matrix([x.expr, 0, 0])
    V = sphere.V_sym(p, EPS0_SYM)
    assert isinstance(V, sympy.Piecewise)
    assert "for |x| ≤ a" in fstr(V) and "for |x| > a" in fstr(V)
    E = sphere.E_sym(p, EPS0_SYM)
    assert "for |x| < a" in fstr(E[0])


def test_total_charge():
    helpers.check_total_charge(SphereSurface(A, rho_s=1e-9), 1e-9 * 4 * math.pi * A**2)
