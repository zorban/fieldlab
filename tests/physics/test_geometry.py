"""Geometry helpers and medium (design D2, D18; charge-sources spec: angles)."""

import numpy as np
import pytest
import sympy

from fieldlab.errors import InvalidInputError
from fieldlab.physics.geometry import angle_frame, as_vector, points_array, unit_vector
from fieldlab.physics.media import Medium
from fieldlab.symbolic import Param, Var
from fieldlab.units import epsilon_0

NORMALS = [(0, 0, 1), (0, 0, -1), (1, 0, 0), (0, 1, 0), (1, 2, 3), (-0.3, 0.4, 0.1)]


@pytest.mark.parametrize("normal", NORMALS)
def test_frame_is_orthonormal_and_right_handed(normal):
    f = angle_frame(normal)
    M = f.matrix()
    assert np.allclose(M @ M.T, np.eye(3), atol=1e-14)
    assert np.allclose(np.cross(f.e0, f.e90), f.n)
    assert np.allclose(np.array(f.e0_s, dtype=float).ravel(), f.e0)
    assert np.allclose(np.array(f.e90_s, dtype=float).ravel(), f.e90)


def test_default_zero_direction_in_xy_plane():
    f = angle_frame((0, 0, 1))
    assert np.allclose(f.e0, [1, 0, 0])  # phi = 0 on +x
    assert np.allclose(f.e90, [0, 1, 0])  # phi = 90° on +y (counter-clockwise from +z)
    assert f.e0_s == sympy.Matrix([1, 0, 0])


def test_default_zero_direction_for_normal_along_x():
    f = angle_frame((1, 0, 0))
    assert np.allclose(f.e0, [0, 1, 0])


def test_explicit_zero_direction():
    f = angle_frame((0, 0, 1), zero_direction=(0, 1, 0))
    assert np.allclose(f.e0, [0, 1, 0])
    assert np.allclose(f.e90, [-1, 0, 0])


def test_zero_direction_parallel_to_normal_is_an_error():
    with pytest.raises(InvalidInputError, match="parallel"):
        angle_frame((0, 0, 1), zero_direction=(0, 0, 2))


def test_zero_normal_is_an_error():
    with pytest.raises(InvalidInputError, match="normal"):
        angle_frame((0, 0, 0))


def test_param_vector():
    a = Param("a", 2.0)
    v = as_vector((a, 0, 0), "center")
    assert np.allclose(v.num, [2, 0, 0]) and v.symbolic
    assert unit_vector(v, "normal").sym == sympy.Matrix([1, 0, 0])


def test_var_in_position_is_an_error():
    with pytest.raises(InvalidInputError, match="evaluation points"):
        as_vector((Var("x"), 0, 0), "at")


def test_points_array():
    arr, single = points_array((1, 2, 3))
    assert arr.shape == (1, 3) and single
    arr, single = points_array(np.zeros((5, 3)))
    assert arr.shape == (5, 3) and not single
    with pytest.raises(InvalidInputError):
        points_array(np.zeros((5, 2)))


def test_medium_forms():
    assert Medium.create().eps_r == 1 and Medium.create().name == "air"
    assert Medium.create("vacuum").eps == epsilon_0
    assert Medium.create(eps_r=4).eps == pytest.approx(4 * epsilon_0)
    p = Medium.create(eps_r=Param("epsilon_r", 2.5))
    assert p.eps_r == 2.5 and str(p.eps_r_expr) == "epsilon_r"


@pytest.mark.parametrize(
    "kwargs", [{"medium": "water"}, {"eps_r": 0}, {"eps_r": -2}, {"medium": "air", "eps_r": 2}]
)
def test_medium_errors_list_accepted_forms(kwargs):
    with pytest.raises(InvalidInputError, match="eps_r"):
        Medium.create(**kwargs)
