"""Result objects (symbolic-results spec), without a System."""

import numpy as np
import pytest
import sympy

from fieldlab.errors import InvalidInputError
from fieldlab.printing import piecewise
from fieldlab.results import NUMERIC_ONLY_NOTE, ScalarResult, VectorResult, format_number
from fieldlab.symbolic import EPS0, Param, Var


def test_format_number():
    assert format_number(8.9875) == "8.99e+00"
    assert format_number(-8.0414e-11) == "-8.04e-11"
    assert format_number(0.0) == "0"


def test_book_problem_4_printing():
    F = VectorResult("F", "N", np.array([1e-27, -8.0414e-11, 0.0]))
    assert str(F) == "F = (0, -8.04e-11, 0) N"


def test_scalar_result_converts_to_float():
    V = ScalarResult("V", "V", 8.9875)
    assert float(V) == 8.9875
    assert np.asarray(V) == 8.9875
    assert str(V) == "V = 8.99e+00 V"


def test_vector_components_and_magnitude():
    F = VectorResult("F", "N", np.array([3.0, 4.0, 0.0]))
    assert isinstance(F.y, ScalarResult) and F.y.unit == "N"
    assert float(F.y) == 4.0
    assert float(F.magnitude) == 5.0
    assert np.allclose(np.array(F), [3, 4, 0])


def test_formula_and_number():
    Q, r = Param("Q", 1e-9), Param("r", 1.0)
    formula = Q.expr / (4 * sympy.pi * EPS0 * r.expr)
    V = ScalarResult("V", "V", 8.98755, formula, params={**Q.params, **r.params})
    assert str(V) == "V = Q/(4·π·ε₀·r) = 8.99e+00 V"
    assert V.formula_value() == pytest.approx(8.98755, rel=1e-5)
    assert r"\varepsilon_{0}" in V.latex()
    assert V._repr_latex_().startswith("$V = ")


def test_numeric_only_note():
    E = VectorResult("E", "V/m", np.array([1.0, 2.0, 3.0]), numeric_only=True)
    assert str(E).endswith(f"({NUMERIC_ONLY_NOTE})")
    assert r"1.00 \cdot 10^{0}" in E.latex()


def test_vector_formula_components_keep_formula():
    a = Param("a", 2.0)
    E = VectorResult("E", "V/m", np.array([0.0, 2.0, 0.0]), sympy.Matrix([0, a.expr, 0]),
                     params=a.params)
    assert E.y.formula == a.expr
    assert E.magnitude.formula == a.expr


def _var_result():
    x = Var("x")

    def evaluator(values):
        xs = values["x"]
        return np.stack([xs**2, np.zeros_like(xs), np.zeros_like(xs)], axis=-1)

    return VectorResult("E", "V/m", None, sympy.Matrix([x.expr**2, 0, 0]),
                        variables=("x",), evaluator=evaluator)


def test_var_result_prints_formula():
    assert str(_var_result()) == "E = (x^2, 0, 0)  [V/m]"


def test_var_result_evaluates_at_a_value():
    E = _var_result()
    at = E(x=0.5)
    assert isinstance(at, VectorResult)
    assert np.allclose(np.array(at), [0.25, 0, 0])
    assert float(E.x(x=3.0)) == 9.0


def test_var_result_evaluates_on_an_array():
    E = _var_result()
    values = E(x=np.array([1.0, 2.0, 3.0]))
    assert values.shape == (3, 3)
    assert np.allclose(values[:, 0], [1, 4, 9])
    assert np.allclose(E.magnitude(x=np.array([1.0, 2.0])), [1, 4])


def test_var_result_without_value_names_the_variable():
    E = _var_result()
    with pytest.raises(InvalidInputError, match=r"x.*result\(x="):
        float(E.x)
    with pytest.raises(InvalidInputError, match="give exactly these"):
        E(y=1.0)


def test_piecewise_formula_prints_branches():
    x, a = Var("x").expr, Param("a", 1.0).expr
    p = piecewise((x / a**3, sympy.Abs(x) <= a), (1 / x**2, sympy.Abs(x) > a))
    E = ScalarResult("E_x", "V/m", None, p, variables=("x",))
    text = str(E)
    assert "for |x| ≤ a" in text and "for |x| > a" in text
    assert r"\begin{cases}" in E.latex()
