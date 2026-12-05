"""Formulas for non-uniform densities: Coulomb integrals reduced to standard forms (design D17).

sympy integrates ``∫ t^n / (t² + D²)^{3/2} dt`` badly when the point's distance ``D`` and the limits
are symbols, but it handles every base form below quickly. So a polynomial density is split into
powers of ``t``, each power is reduced to base forms, and each base form is integrated once with
generic symbols (cached by :mod:`symint`) and then given the actual distance and limits. A density
that is not a polynomial in ``t`` is sent to ``symint`` as it is, under the same time limit.
"""

from __future__ import annotations

import sympy

from fieldlab.physics.electrostatics import symint

T = sympy.Symbol("t_", real=True)
D = sympy.Symbol("D_", positive=True)
LO = sympy.Symbol("lo_", real=True)
#: Integration variable of the formulas: the offset along a body from the point's projection.
TAU = sympy.Symbol("tau_", real=True)
HI = sympy.Symbol("hi_", real=True)

R1, R2, R3, LOG = "1/R", "1/R^2", "1/R^3", "ln R^2"


def _kernel(kind: str, t, d2):
    """The kernel K(t) with R² = t² + d²."""
    r2 = t**2 + d2
    return {R1: 1 / sympy.sqrt(r2), R2: 1 / r2, R3: r2 ** sympy.Rational(-3, 2),
            LOG: sympy.log(r2)}[kind]


def _base(n: int, kind: str) -> sympy.Expr | None:
    """∫_lo^hi t^n·K(t) dt in the generic symbols, reduced where sympy struggles."""
    if kind == R3 and n >= 2:  # t²/R³ = 1/R − D²/R³
        a, b = _base(n - 2, R1), _base(n - 2, R3)
        return None if a is None or b is None else a - D**2 * b
    if kind == R2 and n >= 2:  # t²/R² = 1 − D²/R²
        b = _base(n - 2, R2)
        power = (HI ** (n - 1) - LO ** (n - 1)) / (n - 1)
        return None if b is None else power - D**2 * b
    return symint.integrate(T**n * _kernel(kind, T, D**2), (T, LO, HI))


def kernel_integral(numerator, t: sympy.Symbol, d2, kind: str, lo, hi) -> sympy.Expr | None:
    """``∫_lo^hi numerator(t)·K(t) dt`` with ``K`` one of R1, R2, R3, LOG and R² = t² + d².

    Returns None when sympy cannot do it within the time limit.
    """
    num = sympy.expand(numerator)
    if num == 0:
        return sympy.Integer(0)
    d2 = sympy.simplify(d2)
    if d2 == 0 or not num.is_polynomial(t):
        return symint.integrate(num * _kernel(kind, t, d2), (t, lo, hi))
    total = sympy.Integer(0)
    for (n,), coeff in sympy.Poly(num, t).terms():
        base = _base(n, kind)
        if base is None:
            return None
        total += coeff * base
    return total.xreplace({D: sympy.sqrt(d2), LO: lo, HI: hi})


def integrate(expr, *limits) -> sympy.Expr | None:
    """Plain time-limited integral (see :func:`symint.integrate`)."""
    return symint.integrate(expr, *limits)
