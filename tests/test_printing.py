"""Formula display (design D7)."""

import time

import sympy

from fieldlab.printing import display_name, flatex, fstr, piecewise, simplify_capped
from fieldlab.symbolic import EPS0, Param, Var


def test_display_names():
    assert display_name("rho_s") == "ρ_s"
    assert display_name("epsilon_0") == "ε₀"
    assert display_name("theta") == "θ"
    assert display_name("Q3") == "Q3"
    assert display_name("rho0") == "ρ0"


def test_book_notation():
    a, h, rho = Param("a", 1.0), Param("h", 2.0), Param("rho_s", 1e-9)
    expr = rho.expr / (sympy.pi * EPS0) * sympy.atan(a.expr / h.expr)
    assert fstr(expr) == "ρ_s·arctg(a/h)/(π·ε₀)"
    assert fstr(sympy.log(a.expr)) == "ln(a)"
    assert fstr(sympy.sqrt(a.expr**2 + h.expr**2)) == "√(a^2 + h^2)"


def test_latex():
    a, h = Param("a", 1.0), Param("h", 2.0)
    text = flatex(sympy.atan(a.expr / h.expr) / EPS0)
    assert r"\operatorname{arctg}" in text
    assert r"\varepsilon_{0}" in text
    assert r"\ln" in flatex(sympy.log(a.expr))


def test_floats_are_short():
    assert fstr(sympy.Float(0.2) * Param("a", 1.0).expr) == "0.2·a"


def test_piecewise_shows_each_condition():
    x, a = Var("x").expr, Param("a", 1.0).expr
    p = piecewise((x, sympy.Abs(x) <= a), (1 / x, sympy.Abs(x) > a))
    assert fstr(p) == "{ x, for |x| ≤ a; 1/x, for |x| > a }"
    assert r"\begin{cases}" in flatex(p)


def test_vector_formula():
    a = Param("a", 1.0).expr
    assert fstr(sympy.Matrix([0, a, 0])) == "(0, a, 0)"


def test_simplify_small_expression():
    a = Param("a", 1.0).expr
    assert simplify_capped((a**2 - 1) / (a - 1)) == a + 1


def test_simplify_is_capped_for_large_expressions():
    x = Var("x").expr
    big = sum(sympy.atan((x + k) / (k + 1)) / (x**2 + k + 1) for k in range(60))
    assert sympy.count_ops(big) > 300
    start = time.perf_counter()
    simplify_capped(big)
    assert time.perf_counter() - start < 2.0
