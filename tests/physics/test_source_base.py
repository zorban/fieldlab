"""The source contract with a minimal dummy source (task 4.4)."""

import math

import numpy as np
import pytest
import sympy

from fieldlab.errors import InvalidInputError, SingularPointError
from fieldlab.physics.electrostatics.sources.base import Source
from fieldlab.symbolic import Param
from tests import reference as ref
from tests.physics import helpers


class DummyPoint(Source):
    body = "DummyPoint"

    def __init__(self, Q, at, name=None):
        super().__init__(name)
        self.density = self._charge(Q, None, density_name="q", allowed=(), measure=1.0,
                                    measure_expr=sympy.Integer(1))
        self.at = np.asarray(at, float)

    def distance(self, P):
        return np.linalg.norm(P - self.at, axis=1)

    def E_num(self, P, eps):
        d = P - self.at
        r = np.linalg.norm(d, axis=1)[:, None]
        return self.density.value / (4 * math.pi * eps) * d / r**3

    def V_num(self, P, eps):
        return self.density.value / (4 * math.pi * eps * self.distance(P))

    def E_sym(self, p, eps, p_num=None):
        d = p - sympy.Matrix(self.at.tolist())
        r = sympy.sqrt(d.dot(d))
        return self.density.expr / (4 * sympy.pi * eps) * d / r**3

    def V_sym(self, p, eps, p_num=None):
        d = p - sympy.Matrix(self.at.tolist())
        return self.density.expr / (4 * sympy.pi * eps * sympy.sqrt(d.dot(d)))

    def total_charge(self):
        return self._uniform_total_charge(1.0, sympy.Integer(1))


class DummyInfinite(DummyPoint):
    infinite = True
    body = "DummyLine"

    def __init__(self, Q=None, q=None):
        Source.__init__(self)
        self.density = self._charge(Q, q, density_name="Q_prime", allowed=(), measure=None,
                                    measure_expr=None)


def test_checks_pass_for_a_correct_source():
    q = DummyPoint(Param("Q", 1e-9), at=(0.1, 0, 0))
    pts = helpers.random_points(5, 1.0, keep=lambda p: np.linalg.norm(p - q.at) > 0.01)
    helpers.check_reference(q, lambda p: ref.point(1e-9, q.at, p), pts)
    helpers.check_gradient(q, pts, h=1e-6)
    helpers.check_formula(q, (0.3, 0.2, -0.1))
    helpers.check_total_charge(q, 1e-9)
    assert q.symbolic and q.total_charge().formula is not None


def test_singular_point():
    q = DummyPoint(1e-9, at=(0, 0, 0), name="Q1")
    with pytest.raises(SingularPointError, match="Q1"):
        q.check_points(np.array([[0.0, 0.0, 0.0]]), "E")
    q.check_points(np.array([[1e-6, 0.0, 0.0]]), "E")  # 1 µm away is fine


class DummyFinite(DummyPoint):
    def __init__(self, Q=None, q=None):
        Source.__init__(self)
        self.density = self._charge(Q, q, density_name="q", allowed=(), measure=2.0,
                                    measure_expr=sympy.Integer(2))


def test_exactly_one_of_Q_and_density():
    with pytest.raises(InvalidInputError, match="exactly one"):
        DummyFinite(Q=1.0, q=2.0)
    with pytest.raises(InvalidInputError, match="exactly one"):
        DummyFinite()
    assert DummyFinite(Q=1.0).density.value == 0.5  # total charge spread over measure 2
    assert DummyFinite(q=3.0).density.value == 3.0


def test_infinite_body_rejects_Q():
    with pytest.raises(InvalidInputError, match="takes Q_prime"):
        DummyInfinite(Q=1e-9)
    assert DummyInfinite(q=2e-9).density.value == 2e-9


def test_invalid_name():
    with pytest.raises(InvalidInputError, match="name"):
        DummyPoint(1.0, (0, 0, 0), name="")
