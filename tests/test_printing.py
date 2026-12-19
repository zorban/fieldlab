"""Formula display (design D7)."""

import time

import pytest
import sympy

from fieldlab.printing import (
    display_name,
    flatex,
    fstr,
    latex_name,
    piecewise,
    simplify_capped,
)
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


@pytest.mark.parametrize("name, tex", [
    ("Q_prime", "Q'"), ("Q1_prime", "Q_{1}'"), ("rho_s", r"\rho_{s}"), ("rho0", r"\rho_{0}"),
    ("Q1", "Q_{1}"), ("epsilon_r", r"\varepsilon_{r}"), ("lamda", r"\lambda"),
    ("width", r"\mathrm{width}"), ("xbar", r"\mathrm{xbar}"), ("U_max", r"U_{\mathrm{max}}"),
])
def test_latex_names(name, tex):
    assert latex_name(name) == tex


def test_latex_of_a_prime_to_a_power():
    assert flatex(Param("Q_prime", 1.0).expr ** 2) == "{Q'}^{2}"


def test_latex_floats_are_short():
    a = Param("a", 1.0).expr
    assert flatex(sympy.Float(0.19245008972) * a) == "0.19245 a"
    assert flatex(sympy.Float(2e-9) * a) == r"2 \cdot 10^{-9} a"


def test_latex_products_are_in_the_books_order():
    Q, a, x = Param("Q", 1.0).expr, Param("a", 1.0).expr, Var("x").expr
    eps_r, width = Param("epsilon_r", 2.0).expr, Param("width", 1.0).expr
    k = 16 * sympy.pi * EPS0
    assert flatex(sympy.sqrt(2) * Q / (k * a**2)) == (
        r"\frac{\sqrt{2} Q}{16 \pi \varepsilon_{0} a^{2}}")
    assert flatex(-Q / (k * eps_r * a)) == (
        r"- \frac{Q}{16 \pi \varepsilon_{0} \varepsilon_{r} a}")
    assert flatex(Q * (a - x)) == r"Q \left(a - x\right)"
    assert flatex(3 * 2**x) == r"3 \cdot 2^{x}"
    assert flatex(a * width) == r"a \, \mathrm{width}"


def test_floats_are_short():
    assert fstr(sympy.Float(0.2) * Param("a", 1.0).expr) == "0.2·a"


def test_piecewise_shows_each_condition():
    x, a = Var("x").expr, Param("a", 1.0).expr
    p = piecewise((x, sympy.Abs(x) <= a), (1 / x, sympy.Abs(x) > a))
    assert fstr(p) == "{ x, for |x| ≤ a; 1/x, for |x| > a }"
    tex = flatex(p)
    assert r"\begin{cases}" in tex
    assert r"\left|{x}\right| \leq a" in tex and r"\left|{x}\right| > a" in tex
    # sympy turns a condition round; the variable still comes first
    assert flatex(sympy.Ge(a, sympy.Abs(x))) == r"\left|{x}\right| \leq a"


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
