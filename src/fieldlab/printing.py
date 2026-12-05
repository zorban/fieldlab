"""Formula display in the course's notation, and size-capped simplification.

* Greek names become letters (``rho_s`` → ``ρ_s``, ``theta`` → ``θ``), numeric subscripts become
  subscript digits (``epsilon_0`` → ``ε₀``).
* ``atan`` prints as ``arctg`` and ``log`` as ``ln``, as in the book.
* Products print with ``·`` and powers with ``^``; ``|x|`` for absolute values.
"""

from __future__ import annotations

import sympy
from sympy.matrices import MatrixBase
from sympy.printing.latex import LatexPrinter
from sympy.printing.str import StrPrinter

GREEK = {
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε", "zeta": "ζ",
    "eta": "η", "theta": "θ", "iota": "ι", "kappa": "κ", "lambda": "λ", "lamda": "λ", "mu": "μ",
    "nu": "ν", "xi": "ξ", "omicron": "ο", "pi": "π", "rho": "ρ", "sigma": "σ", "tau": "τ",
    "upsilon": "υ", "phi": "φ", "chi": "χ", "psi": "ψ", "omega": "ω",
    "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ", "Xi": "Ξ", "Pi": "Π",
    "Sigma": "Σ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω",
}
_SUB_DIGITS = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")

#: Expressions with more operations than this are not passed to sympy.simplify.
SIMPLIFY_OPS_LIMIT = 300


def display_name(name: str) -> str:
    """``rho_s`` → ``ρ_s``, ``epsilon_0`` → ``ε₀``, ``theta`` → ``θ``, ``rho0`` → ``ρ0``,
    ``Q1`` → ``Q1``."""
    head, sep, tail = name.partition("_")
    letters = head.rstrip("0123456789")
    head = GREEK.get(letters, letters) + head[len(letters):]
    if not sep:
        return head
    if tail.isdigit():
        return head + tail.translate(_SUB_DIGITS)
    return head + "_" + GREEK.get(tail, tail)


def _has_var(expr) -> bool:
    from fieldlab.symbolic import VarSymbol

    return any(isinstance(s, VarSymbol) for s in expr.free_symbols)


def piecewise(*branches) -> sympy.Piecewise:
    """A Piecewise that keeps every branch condition as written (for display)."""
    return sympy.Piecewise(*branches, evaluate=False)


class _StrPrinter(StrPrinter):
    def _print_Symbol(self, expr):
        return display_name(expr.name)

    _print_ParamSymbol = _print_VarSymbol = _print_CoordSymbol = _print_ConstSymbol = (
        _print_Symbol
    )

    def _print_Float(self, expr):
        text = f"{float(expr):.6g}"
        return text.replace("e-0", "e-").replace("e+0", "e+")

    def _print_Pi(self, expr):
        return "π"

    def _print_atan(self, expr):
        return f"arctg({self._print(expr.args[0])})"

    def _print_log(self, expr):
        return f"ln({self._print(expr.args[0])})"

    def _print_Abs(self, expr):
        return f"|{self._print(expr.args[0])}|"

    def _print_Relational(self, expr):
        ops = {"<=": "≤", ">=": "≥", "<": "<", ">": ">", "==": "=", "!=": "≠"}
        flip = {"<=": ">=", ">=": "<=", "<": ">", ">": "<", "==": "==", "!=": "!="}
        lhs, op, rhs = expr.lhs, expr.rel_op, expr.rhs
        if _has_var(rhs) and not _has_var(lhs):  # "a ≥ |x|" reads better as "|x| ≤ a"
            lhs, op, rhs = rhs, flip[op], lhs
        return f"{self._print(lhs)} {ops.get(op, op)} {self._print(rhs)}"

    def _print_Piecewise(self, expr):
        parts = []
        for value, cond in expr.args:
            cond_text = "otherwise" if cond == sympy.true else f"for {self._print(cond)}"
            parts.append(f"{self._print(value)}, {cond_text}")
        return "{ " + "; ".join(parts) + " }"


_STR = _StrPrinter({"full_prec": False, "order": "none"})


def fstr(expr) -> str:
    """A formula as text in the course's notation."""
    if isinstance(expr, MatrixBase):
        return "(" + ", ".join(fstr(e) for e in expr) + ")"
    text = _STR.doprint(sympy.sympify(expr))
    return text.replace("sqrt(", "√(").replace("**", "^").replace("*", "·")


class _LatexPrinter(LatexPrinter):
    def __init__(self):
        super().__init__({"ln_notation": True, "mul_symbol": "dot"})

    def _print_Symbol(self, expr, style="plain"):
        return super()._print_Symbol(expr, style).replace(r"\epsilon", r"\varepsilon")

    _print_ParamSymbol = _print_VarSymbol = _print_CoordSymbol = _print_ConstSymbol = (
        _print_Symbol
    )

    def _print_atan(self, expr, exp=None):
        arg = self._print(expr.args[0])
        text = rf"\operatorname{{arctg}}{{\left({arg} \right)}}"
        return f"{text}^{{{exp}}}" if exp else text


_LATEX = _LatexPrinter()


def flatex(expr) -> str:
    """A formula as LaTeX in the course's notation."""
    if isinstance(expr, MatrixBase):
        return r"\left(" + ",\\ ".join(flatex(e) for e in expr) + r"\right)"
    return _LATEX.doprint(sympy.sympify(expr))


def _explicit_piecewise(pw: sympy.Piecewise, limit: int) -> sympy.Piecewise:
    """Simplify each branch on its own and write a final "otherwise" as the explicit opposite
    of the earlier conditions (``|x| > a``), so every branch shows its condition."""
    branches, earlier = [], []
    for expr, cond in pw.args:
        if cond == sympy.true and earlier:
            cond = sympy.And(*(sympy.Not(c) for c in earlier))
        branches.append((simplify_capped(expr, limit), cond))
        earlier.append(cond)
    return piecewise(*branches)


def simplify_capped(expr, limit: int = SIMPLIFY_OPS_LIMIT):
    """``sympy.simplify`` for small expressions; large ones are returned unchanged.

    Keeps simplification from hanging on big multi-source formulas. (Even ``together`` +
    ``cancel`` takes seconds on a sum of many fractions and makes it longer, not shorter.)
    """
    if isinstance(expr, MatrixBase):
        return expr.applyfunc(lambda e: simplify_capped(e, limit))
    expr = sympy.sympify(expr)
    if expr.has(sympy.Piecewise):
        folded = sympy.piecewise_fold(expr)
        if isinstance(folded, sympy.Piecewise):
            return _explicit_piecewise(folded, limit)
    if expr.is_number and not expr.free_symbols:
        return sympy.nsimplify(expr) if expr.is_Rational else expr
    if sympy.count_ops(expr) <= limit:
        return sympy.simplify(expr)
    return expr
