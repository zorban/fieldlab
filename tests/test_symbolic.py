"""Param, Var, coordinate symbols (symbolic-results spec; design D4)."""

import math

import numpy as np
import pytest
import sympy

from fieldlab.coords import phi, r, theta
from fieldlab.errors import InvalidInputError
from fieldlab.printing import fstr
from fieldlab.symbolic import (
    Param,
    ParamSymbol,
    SymValue,
    Var,
    as_input,
    as_point,
    cos,
    merge_params,
    pi,
    sqrt,
)
from fieldlab.units import deg, m, mm, nC


def test_param_keeps_formula_and_value():
    a = Param("a", 5 * mm)
    b = -2 * a + a / 2
    assert isinstance(b, SymValue)
    assert float(b) == pytest.approx(-1.5 * 5e-3)
    assert fstr(b.expr) == "-3·a/2"


def test_param_in_point_gives_value():
    a = Param("a", 5 * mm)
    point = as_point((-a, 0, 0))
    assert point[0].value == pytest.approx(-0.005)
    assert point[0].expr == -a.expr
    assert point[0].symbolic


def test_arithmetic_with_numpy_scalars_and_powers():
    a = Param("a", 2.0)
    assert float(np.float64(3.0) * a) == 6.0
    assert float(a**2) == 4.0
    assert float(2**a) == 4.0
    assert float(abs(-a)) == 2.0
    assert float(sqrt(a**2)) == 2.0
    assert fstr(sqrt(a**2).expr) == "a"  # positive assumption


def test_greek_names():
    rho_s = Param("rho_s", 1 * nC / m**2)
    assert fstr(rho_s.expr) == "ρ_s"
    assert fstr(Param("epsilon_r", 4).expr) == "ε_r"
    assert fstr(theta.expr) == "θ"
    assert fstr(phi.expr) == "φ"
    assert fstr(Param("Q1", 1).expr) == "Q1"
    assert fstr(Param("Q_1", 1).expr) == "Q₁"


@pytest.mark.parametrize("name", ["1a", "a b", "", "for", 3])
def test_invalid_param_name(name):
    with pytest.raises(InvalidInputError, match="Python-style name"):
        Param(name, 1.0)


@pytest.mark.parametrize("value", ["5", None, 1 + 2j, float("nan"), True])
def test_invalid_param_value(value):
    with pytest.raises(InvalidInputError):
        Param("a", value)


def test_var_has_no_value():
    x = Var("x")
    with pytest.raises(InvalidInputError, match="free variable"):
        float(x + 1)


def test_var_rejected_where_not_allowed():
    with pytest.raises(InvalidInputError, match="only supported in evaluation points"):
        as_input(Var("x"), "Q")
    assert as_input(Var("x"), "x", allow_var=True).value is None


def test_coord_rejected_outside_densities():
    with pytest.raises(InvalidInputError, match="Var"):
        as_point((r, 0, 0))


def test_same_name_different_value_is_an_error():
    with pytest.raises(InvalidInputError, match="'a'"):
        Param("a", 1.0) + Param("a", 2.0)
    with pytest.raises(InvalidInputError, match="'a'"):
        Param("a", 1.0) + Param("a", -1.0)
    a = Param("a", 1.0)
    assert float(a + a) == 2.0  # the same Param twice is fine


def test_merge_params():
    a, b = Param("a", 1.0), Param("b", 2.0)
    merged = merge_params(a.params, b.params, a.params)
    assert {s.name: v for s, v in merged.items()} == {"a": 1.0, "b": 2.0}
    assert all(isinstance(s, ParamSymbol) for s in merged)


def test_param_var_and_coord_symbols_are_distinct():
    from fieldlab.coords import x as coord_x

    assert Var("x").expr != coord_x.expr
    assert Param("x", 1.0).expr != Var("x").expr


def test_angle_becomes_exact_pi():
    angle = as_input(180 * deg, "angle", angle=True)
    assert angle.expr == sympy.pi
    assert sympy.sin(angle.expr) == 0
    assert as_input(90 * deg, angle=True).expr == sympy.pi / 2
    assert as_input(1.0, angle=True).expr == 1  # not a multiple of π: unchanged


def test_math_helpers_on_floats_and_params():
    assert cos(0.0) == 1.0
    a = Param("a", 0.0 + math.pi / 3)
    assert float(cos(a)) == pytest.approx(0.5)
    assert float(pi) == pytest.approx(math.pi)


def test_rejects_non_numbers():
    with pytest.raises(InvalidInputError, match="number or a Param"):
        as_input("5 mm", "radius")
    with pytest.raises(InvalidInputError, match="three coordinates"):
        as_point((1, 2))
    with pytest.raises(InvalidInputError, match="finite"):
        as_input(float("inf"), "radius")
