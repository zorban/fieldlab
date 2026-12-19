"""Result objects (symbolic-results spec), without a System."""

import numpy as np
import pytest
import sympy

from fieldlab import results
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
    assert V.latex() == r"\frac{Q}{4 \pi \varepsilon_{0} r}"
    assert V._repr_latex_() == rf"${{V = {V.latex()}}} = {{8.99\,\mathrm{{V}}}}$"


def test_numeric_only_note():
    E = VectorResult("E", "V/m", np.array([1.0, 2.0, 3.0]), numeric_only=True)
    assert str(E).endswith(f"({NUMERIC_ONLY_NOTE})")
    assert E.latex() == r"\left(1.00,\ 2.00,\ 3.00\right)"
    assert E.full_latex() == (rf"{{E = {E.latex()}\,\mathrm{{V/m}}}}"
                              rf"\;\;\text{{({NUMERIC_ONLY_NOTE})}}")


def test_full_latex_of_a_number():
    F = VectorResult("F", "N", np.array([0.0, -8.0414e-11, 0.0]))
    assert F.full_latex() == r"{F = \left(0,\ -8.04 \cdot 10^{-11},\ 0\right)\,\mathrm{N}}"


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
    assert _var_result().full_latex() == r"{E = \left(x^{2},\ 0,\ 0\right)}\;\;[\mathrm{V/m}]"


def test_a_line_in_words_has_no_latex():
    V = ScalarResult("V", "V", None, variables=("x",), numeric_only=True)
    assert "evaluate it with" in str(V)
    assert V.full_latex() is None and V._repr_latex_() is None


def test_on_text_hears_of_every_text_but_not_of_repr(monkeypatch):
    V, heard = ScalarResult("V", "V", 8.9875), []
    text = str(V)
    monkeypatch.setattr(results, "on_text", lambda result, text: heard.append((result, text)))
    assert [str(V), f"{V}", "{}".format(V), "%s" % V] == [text] * 4     # noqa: UP031, UP032
    assert heard == [(V, text)] * 4
    assert repr(V) == repr([V])[1:-1] == f"<ScalarResult {text}>"
    assert len(heard) == 4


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
