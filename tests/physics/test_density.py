"""Densities in three forms (charge-sources spec; design D15)."""

import math

import numpy as np
import pytest

from fieldlab.coords import phi, r, theta, x
from fieldlab.errors import InvalidInputError, NotSupportedError
from fieldlab.physics.electrostatics.density import as_density
from fieldlab.symbolic import Param, Var, cos

RING = dict(body="Ring", what="Q_prime", allowed=("phi", "x", "y", "z"))
BALL = dict(body="Ball", what="rho", allowed=("r",),
            unsupported={c: "a ball density may only depend on r for now"
                         for c in ("theta", "phi", "x", "y", "z")})


def test_uniform_number_and_param():
    d = as_density(2.0, **RING)
    assert d.uniform and d.value == 2.0 and not d.symbolic
    assert np.allclose(d(phi=np.zeros(4)), 2.0)
    q = Param("q", 3.0)
    d = as_density(2 * q, **RING)
    assert d.uniform and d.value == 6.0 and d.symbolic


def test_expression():
    rho0, a = Param("rho0", 2.0), Param("a", 0.5)
    d = as_density(rho0 * r / a, **BALL)
    assert d.kind == "expression" and d.coords == ("r",) and d.has_formula and d.symbolic
    assert np.allclose(d(r=np.array([0.0, 0.25, 0.5])), [0, 1, 2])


def test_expression_constant_in_used_coordinate_broadcasts():
    d = as_density(0 * phi + 1.5, **RING)
    assert d(phi=np.zeros(3)).shape == (3,)


def test_expression_with_two_coordinates():
    d = as_density(cos(phi) * x, **RING)
    assert d.coords == ("phi", "x")
    assert d(phi=np.array([0.0, math.pi]), x=np.array([2.0, 2.0])) == pytest.approx([2, -2])


def test_callable_vectorized_and_scalar_only():
    d = as_density(lambda r: 3 * r**2, **BALL)
    assert d.kind == "callable" and not d.has_formula
    assert np.allclose(d(r=np.array([1.0, 2.0])), [3, 12])
    d = as_density(lambda phi: math.cos(phi), **RING)  # works only on scalars
    assert np.allclose(d(phi=np.array([0.0, math.pi])), [1, -1])


def test_coordinate_the_body_does_not_accept():
    with pytest.raises(InvalidInputError, match="phi, x, y, z"):
        as_density(Param("Q0", 1.0) * theta, **RING)
    with pytest.raises(InvalidInputError, match="phi, x, y, z"):
        as_density(lambda theta: theta, **RING)
    with pytest.raises(InvalidInputError, match="phi, x, y, z"):
        as_density(lambda t: t, **RING)


def test_ball_density_depending_on_direction():
    with pytest.raises(NotSupportedError, match="only depend on r"):
        as_density(Param("rho0", 1.0) * cos(theta), **BALL)
    with pytest.raises(NotSupportedError, match="only depend on r"):
        as_density(lambda r, phi: r, **BALL)


def test_uniform_only_body():
    with pytest.raises(InvalidInputError, match="only a uniform charge"):
        as_density(lambda s: s, body="InfiniteLine", what="Q_prime", allowed=())


def test_var_in_density_is_an_error():
    with pytest.raises(InvalidInputError):
        as_density(Var("t") * r, **BALL)
    with pytest.raises(InvalidInputError, match="evaluation points"):
        as_density(Var("t"), **BALL)
