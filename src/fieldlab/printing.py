"""Formula display in the course's notation, and size-capped simplification.

* Greek names become letters (``rho_s`` → ``ρ_s``, ``theta`` → ``θ``), numeric subscripts become
  subscript digits (``epsilon_0`` → ``ε₀``).
* ``atan`` prints as ``arctg`` and ``log`` as ``ln``, as in the book.
* Products print with ``·`` and powers with ``^``; ``|x|`` for absolute values.
* In LaTeX, factors are ordered as in the book (``16 π ε₀ a²``) and ``Q_prime`` is ``Q'``.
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


def latex_name(name: str) -> str:
    r"""A symbol's name as LaTeX: ``rho_s`` → ``\rho_{s}``, ``Q1`` → ``Q_{1}``,
    ``Q_prime`` → ``Q'``, ``width`` → ``\mathrm{width}``."""
    stem = name.removesuffix("_prime") or name
    prime = "'" if stem != name else ""
    head, _, tail = stem.partition("_")
    letters = head.rstrip("0123456789")
    subscripts = [head[len(letters):], *(_latex_word(part) for part in tail.split("_"))]
    sub = ",".join(s for s in subscripts if s)
    return _latex_word(letters) + (f"_{{{sub}}}" if sub else "") + prime


def _latex_word(word: str) -> str:
    if word in GREEK:
        special = {"epsilon": r"\varepsilon", "lamda": r"\lambda", "omicron": "o"}
        return special.get(word, "\\" + word)
    return word if len(word.rstrip("0123456789")) <= 1 else rf"\mathrm{{{word}}}"


def _has_var(expr) -> bool:
    from fieldlab.symbolic import VarSymbol

    return any(isinstance(s, VarSymbol) for s in expr.free_symbols)


def piecewise(*branches) -> sympy.Piecewise:
    """A Piecewise that keeps every branch condition as written (for display)."""
    return sympy.Piecewise(*branches, evaluate=False)


def _short_float(expr) -> str:
    return f"{float(expr):.6g}".replace("e-0", "e-").replace("e+0", "e+")


def _var_on_the_left(relation):
    """The sides and the sign of a condition: "a ≥ |x|" reads better as "|x| ≤ a"."""
    flip = {"<=": ">=", ">=": "<=", "<": ">", ">": "<", "==": "==", "!=": "!="}
    lhs, op, rhs = relation.lhs, relation.rel_op, relation.rhs
    if _has_var(rhs) and not _has_var(lhs):
        return rhs, flip[op], lhs
    return lhs, op, rhs


class _StrPrinter(StrPrinter):
    def _print_Symbol(self, expr):
        return display_name(expr.name)

    _print_ParamSymbol = _print_VarSymbol = _print_CoordSymbol = _print_ConstSymbol = (
        _print_Symbol
    )

    def _print_Float(self, expr):
        return _short_float(expr)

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
        lhs, op, rhs = _var_on_the_left(expr)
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
        super().__init__({"ln_notation": True, "fold_frac_powers": True})

    def _print_Symbol(self, expr, style="plain"):
        return latex_name(expr.name)

    _print_ParamSymbol = _print_VarSymbol = _print_CoordSymbol = _print_ConstSymbol = (
        _print_Symbol
    )

    def parenthesize_super(self, s):
        return f"{{{s}}}" if "'" in s else super().parenthesize_super(s)    # {Q'}^{2}

    def _print_Float(self, expr):
        digits, _, exponent = _short_float(expr).partition("e")
        return rf"{digits} \cdot 10^{{{int(exponent)}}}" if exponent else digits

    def _print_Mul(self, expr):
        """sympy's printer orders factors by name; here they are in the book's order."""
        sign = ""
        if expr.could_extract_minus_sign():
            expr, sign = -expr, "- "
            if expr.is_Add:
                return rf"- \left({self._print(expr)}\right)"
        numerator, denominator = sympy.fraction(expr, exact=True)
        if denominator == 1:
            return sign + self._product(expr)
        return rf"{sign}\frac{{{self._product(numerator)}}}{{{self._product(denominator)}}}"

    def _product(self, expr) -> str:
        if not expr.is_Mul:
            return self._print(expr)
        factors = sorted(expr.as_ordered_factors(), key=_place_in_product)
        text = factor_before = ""
        for i, factor in enumerate(factors):
            part = self._print(factor)
            if self._needs_mul_brackets(factor, first=i == 0, last=i == len(factors) - 1):
                part = rf"\left({part}\right)"
            if not text:
                text = part
            elif part[0].isdigit():
                text += rf" \cdot {part}"
            elif r"\mathrm" in part + factor_before:   # "width a", not "widtha"
                text += rf" \, {part}"
            else:
                text += f" {part}"
            factor_before = part
        return text

    def _print_Relational(self, expr):
        ops = {"<=": r"\leq", ">=": r"\geq", "==": "=", "!=": r"\neq"}
        lhs, op, rhs = _var_on_the_left(expr)
        return f"{self._print(lhs)} {ops.get(op, op)} {self._print(rhs)}"

    def _print_Piecewise(self, expr):
        rows = []
        for value, cond in expr.args:
            when = (r"\text{otherwise}" if cond == sympy.true
                    else rf"\text{{for}}\: {self._print(cond)}")
            rows.append(rf"\displaystyle {self._print(value)} & {when}")
        return rf"\begin{{cases}} {r' \\[6pt] '.join(rows)} \end{{cases}}"

    def _print_atan(self, expr, exp=None):
        arg = self._print(expr.args[0])
        text = rf"\operatorname{{arctg}}{{\left({arg} \right)}}"
        return f"{text}^{{{exp}}}" if exp else text


def _place_in_product(factor) -> int:
    """Numbers, π, ε₀ and ε_r come first, in this order; the rest stay in sympy's order."""
    base = factor.as_base_exp()[0]
    if factor.is_Number:
        return 0
    if base == sympy.pi:
        return 2
    if factor.is_number:        # √2
        return 1
    return {"epsilon_0": 3, "epsilon_r": 4}.get(getattr(base, "name", None), 5)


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
