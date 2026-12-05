"""PointCharge (charge-sources spec: Point charge)."""

import numpy as np
import pytest

from fieldlab.errors import InvalidInputError, SingularPointError
from fieldlab.physics.electrostatics.sources.point import PointCharge
from fieldlab.symbolic import Param
from fieldlab.units import nC
from tests import reference as ref
from tests.physics import helpers

EPS0 = helpers.EPS0


def test_coulomb_field():
    q = PointCharge(1 * nC, at=(0, 0, 0))
    E = q.E_num(np.array([[1.0, 0, 0]]), EPS0)[0]
    assert E == pytest.approx([8.98755e0, 0, 0], rel=1e-6)
    assert q.V_num(np.array([[1.0, 0, 0]]), EPS0)[0] == pytest.approx(8.98755, rel=1e-6)


def test_many_points_equal_single_points():
    q = PointCharge(2 * nC, at=(0.1, -0.2, 0.3))
    pts = helpers.random_points(6, 1.0, seed=3)
    many = q.E_num(pts, EPS0)
    for i, p in enumerate(pts):
        assert np.allclose(q.E_num(p[None], EPS0)[0], many[i], rtol=1e-15)


def test_medium_scaling():
    q = PointCharge(1 * nC)
    P = np.array([[0.3, 0.1, 0.2]])
    assert np.allclose(q.E_num(P, 4 * EPS0), q.E_num(P, EPS0) / 4, rtol=1e-14)
    assert np.allclose(q.V_num(P, 4 * EPS0), q.V_num(P, EPS0) / 4, rtol=1e-14)


def test_reference_and_gradient():
    q = PointCharge(-3 * nC, at=(0.05, 0.02, -0.1))
    pts = helpers.random_points(8, 0.5, seed=1,
                                keep=lambda p: np.linalg.norm(p - q.at.num) > 0.01)
    helpers.check_reference(q, lambda p: ref.point(-3e-9, q.at.num, p), pts)
    helpers.check_gradient(q, pts, h=1e-6)


def test_singular_point():
    q = PointCharge(1 * nC, at=(1, 2, 3))
    with pytest.raises(SingularPointError, match="point charge's position"):
        q.check_points(np.array([[1.0, 2.0, 3.0]]), "E")
    with pytest.raises(SingularPointError):
        q.check_points(np.array([[1.0, 2.0, 3.0]]), "V")


def test_formula():
    Q, a = Param("Q", 1 * nC), Param("a", 0.2)
    q = PointCharge(Q, at=(-a, 0, 0))
    _, V_f = helpers.check_formula(q, (0.1, 0.3, 0.0))
    assert Q.expr in V_f.free_symbols and a.expr in V_f.free_symbols


def test_rejects_function_charge():
    with pytest.raises(InvalidInputError):
        PointCharge(lambda x: x)
