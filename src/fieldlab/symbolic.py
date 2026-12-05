"""Param, Var and coordinate symbols: values that carry both a formula and a number.

* ``Param("a", 5 * mm)`` stands for the symbol ``a`` in formulas and for 0.005 in numbers.
* ``Var("x")`` is a free variable with no value. It is allowed only in evaluation points, so a
  result can be a formula in ``x`` (evaluate it later with ``result(x=...)``).
* Coordinate symbols (``fieldlab.coords``: ``x, y, z, s, r, theta, phi``) are allowed only in charge
  densities given as functions, for example ``rho0 * r / a``.

Arithmetic between them, numbers and unit constants keeps both the formula and the number::

    a = Param("a", 5 * mm)
    b = -2 * a          # formula -2*a, value -0.01
    float(b)            # -0.01

Sign assumptions: a Param's symbol is assumed positive when its value is positive (negative when
negative). This lets formulas simplify (``sqrt(a**2) -> a``), and it means a formula is valid for
values of the same sign as the Param's value.
"""

from __future__ import annotations

import keyword
import math
import numbers
from collections.abc import Mapping
from dataclasses import dataclass, field
from fractions import Fraction

import numpy as np
import sympy

from fieldlab.errors import InvalidInputError

# --------------------------------------------------------------------------------------------------
# Symbol classes. Separate subclasses keep a Param "x", a Var "x" and the coordinate x distinct
# (sympy caches symbols by class, name and assumptions), and tell us what each symbol is.
# --------------------------------------------------------------------------------------------------


class ParamSymbol(sympy.Symbol):
    """Symbol of a :class:`Param`."""


class VarSymbol(sympy.Symbol):
    """Symbol of a :class:`Var` (free variable)."""


class CoordSymbol(sympy.Symbol):
    """A coordinate symbol, usable only inside charge densities."""


class ConstSymbol(sympy.Symbol):
    """A physical constant shown as a symbol in formulas (``ε₀``)."""


#: ε₀ as it appears in formulas.
EPS0 = ConstSymbol("epsilon_0", positive=True)
#: Values of the constant symbols, for turning a formula into a number.
CONSTANTS: dict[sympy.Symbol, float] = {EPS0: 8.8541878188e-12}


# --------------------------------------------------------------------------------------------------
# SymValue
# --------------------------------------------------------------------------------------------------


class SymValue:
    """A sympy expression plus the values of the Params it contains.

    Users meet it as :class:`Param`, :class:`Var`, a coordinate symbol, or the result of
    arithmetic on those.
    """

    __slots__ = ("expr", "params")
    # Make numpy defer to our reflected operators (np.float64(2) * a -> a.__rmul__).
    __array_ufunc__ = None

    def __init__(self, expr: sympy.Expr, params: Mapping[ParamSymbol, float] | None = None):
        self.expr = sympy.sympify(expr)
        self.params: dict[ParamSymbol, float] = dict(params or {})

    # -- what it contains --------------------------------------------------------------------
    @property
    def vars(self) -> set[VarSymbol]:
        return {s for s in self.expr.free_symbols if isinstance(s, VarSymbol)}

    @property
    def coords(self) -> set[CoordSymbol]:
        return {s for s in self.expr.free_symbols if isinstance(s, CoordSymbol)}

    @property
    def value(self) -> float:
        """The number this value stands for (Params replaced by their values)."""
        if self.vars:
            names = ", ".join(sorted(v.name for v in self.vars))
            raise InvalidInputError(
                f"this value depends on the free variable(s) {names} and has no single number"
            )
        if self.coords:
            names = ", ".join(sorted(c.name for c in self.coords))
            raise InvalidInputError(
                f"this value depends on the coordinate(s) {names}; it is a density function, "
                "not a number"
            )
        return float(self.expr.evalf(subs=self.params))

    def __float__(self) -> float:
        return self.value

    # -- arithmetic -------------------------------------------------------------------------------
    def _binary(self, other, op, reflected=False):
        other = _lift(other)
        if other is None:
            return NotImplemented
        a, b = (other, self) if reflected else (self, other)
        return SymValue(op(a.expr, b.expr), merge_params(a.params, b.params))

    def __add__(self, o):
        return self._binary(o, lambda a, b: a + b)

    def __radd__(self, o):
        return self._binary(o, lambda a, b: a + b, True)

    def __sub__(self, o):
        return self._binary(o, lambda a, b: a - b)

    def __rsub__(self, o):
        return self._binary(o, lambda a, b: a - b, True)

    def __mul__(self, o):
        return self._binary(o, lambda a, b: a * b)

    def __rmul__(self, o):
        return self._binary(o, lambda a, b: a * b, True)

    def __truediv__(self, o):
        return self._binary(o, lambda a, b: a / b)

    def __rtruediv__(self, o):
        return self._binary(o, lambda a, b: a / b, True)

    def __pow__(self, o):
        return self._binary(o, lambda a, b: a**b)

    def __rpow__(self, o):
        return self._binary(o, lambda a, b: a**b, True)

    def __neg__(self):
        return SymValue(-self.expr, self.params)

    def __pos__(self):
        return self

    def __abs__(self):
        return SymValue(sympy.Abs(self.expr), self.params)

    # -- display ----------------------------------------------------------------------------------
    def __str__(self) -> str:
        from fieldlab.printing import fstr

        return fstr(self.expr)

    def __repr__(self) -> str:
        from fieldlab.printing import fstr

        if self.vars or self.coords:
            return f"<{fstr(self.expr)}>"
        return f"<{fstr(self.expr)} = {self.value:.6g}>"

    def _repr_latex_(self) -> str:
        from fieldlab.printing import flatex

        return f"${flatex(self.expr)}$"


def Param(name: str, value) -> SymValue:
    """A named quantity: the symbol ``name`` in formulas, ``value`` in numbers.

    Example::

        from fieldlab import Param
        from fieldlab.units import mm, nC, m
        a = Param("a", 5 * mm)
        rho_s = Param("rho_s", 1 * nC / m**2)    # shown as ρ_s in formulas

    The symbol is assumed positive when the value is positive (negative when negative), so
    formulas are valid for values of that sign.
    """
    if not isinstance(name, str) or not name.isidentifier() or keyword.iskeyword(name):
        raise InvalidInputError(
            f"Param name {name!r} is not valid: use a Python-style name such as 'a', 'Q1' or "
            "'rho_s' (letters, digits and underscores, not starting with a digit)"
        )
    if isinstance(value, SymValue) or not _is_real_number(value):
        raise InvalidInputError(
            f"Param {name!r} needs a real number as its value, for example Param('a', 5 * mm); "
            f"got {value!r}"
        )
    value = float(value)
    if not math.isfinite(value):
        raise InvalidInputError(f"Param {name!r} needs a finite value; got {value}")
    if value > 0:
        sym = ParamSymbol(name, positive=True)
    elif value < 0:
        sym = ParamSymbol(name, negative=True)
    else:
        sym = ParamSymbol(name, real=True)
    return SymValue(sym, {sym: value})


def Var(name: str) -> SymValue:
    """A free variable for evaluation points.

    Example::

        from fieldlab import PointCharge, System, Var
        x = Var("x")
        s = System()
        s.add(PointCharge(1e-9))
        E = s.E(at=(x, 0.1, 0))       # a formula in x
        print(E)
        print(E(x=0.05))              # a number; E(x=numpy_array) gives one value per element
    """
    if not isinstance(name, str) or not name.isidentifier() or keyword.iskeyword(name):
        raise InvalidInputError(
            f"Var name {name!r} is not valid: use a Python-style name such as 'x' or 'z1'"
        )
    return SymValue(VarSymbol(name, real=True))


def Coord(name: str, **assumptions) -> SymValue:
    """A coordinate symbol (internal; use the ones in :mod:`fieldlab.coords`)."""
    return SymValue(CoordSymbol(name, **(assumptions or {"real": True})))


# --------------------------------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------------------------------


def _is_real_number(x) -> bool:
    return isinstance(x, numbers.Real) and not isinstance(x, bool)


def _number_expr(x: float) -> sympy.Expr:
    """sympy form of a plain number: integers stay exact, other floats become Float."""
    if isinstance(x, numbers.Integral):
        return sympy.Integer(int(x))
    x = float(x)
    if x.is_integer() and abs(x) < 1e15:
        return sympy.Integer(int(x))
    return sympy.Float(x)


def _lift(x) -> SymValue | None:
    if isinstance(x, SymValue):
        return x
    if _is_real_number(x):
        return SymValue(_number_expr(x))
    if isinstance(x, np.ndarray) and x.shape == () and np.isrealobj(x):
        return SymValue(_number_expr(float(x)))
    return None


def merge_params(*dicts: Mapping[ParamSymbol, float]) -> dict[ParamSymbol, float]:
    """Merge Param value maps; two Params with one name but different values are an error."""
    out: dict[ParamSymbol, float] = {}
    by_name: dict[str, tuple[ParamSymbol, float]] = {}
    for d in dicts:
        for sym, val in d.items():
            seen = by_name.get(sym.name)
            if seen is not None and (seen[0] != sym or seen[1] != val):
                raise InvalidInputError(
                    f"two different Params are both named {sym.name!r} "
                    f"(values {seen[1]:g} and {val:g}); give each Param its own name"
                )
            by_name[sym.name] = (sym, val)
            out[sym] = val
    return out


def exact_angle(value: float) -> sympy.Expr:
    """sympy form of an angle: rational multiples of π (to 1e-12) become exact."""
    k = value / math.pi
    frac = Fraction(k).limit_denominator(720)
    if abs(float(frac) - k) <= 1e-12 * max(1.0, abs(k)):
        return sympy.Rational(frac.numerator, frac.denominator) * sympy.pi
    return _number_expr(value)


@dataclass
class Input:
    """A user input split into its number and its formula."""

    value: float | None  # None when it depends on a Var
    expr: sympy.Expr
    params: dict[ParamSymbol, float] = field(default_factory=dict)

    @property
    def symbolic(self) -> bool:
        """True when a Param or Var is involved (so results should carry formulas)."""
        return any(isinstance(s, ParamSymbol | VarSymbol) for s in self.expr.free_symbols)


def as_input(x, what: str = "value", *, allow_var: bool = False, angle: bool = False) -> Input:
    """Normalise a number, Param or arithmetic on Params into an :class:`Input`.

    ``what`` names the parameter in error messages. ``allow_var`` permits free variables
    (evaluation points only). ``angle`` turns multiples of π into exact π in formulas.
    """
    if isinstance(x, SymValue):
        if x.coords:
            raise InvalidInputError(
                f"{what}: coordinate symbols ({', '.join(sorted(c.name for c in x.coords))}) "
                "are only for charge densities given as functions. For a free variable in an "
                "evaluation point use Var, for example x = Var('x')."
            )
        if x.vars and not allow_var:
            raise InvalidInputError(
                f"{what}: free variables (Var) are only supported in evaluation points, "
                "not in source definitions or the medium. Use a Param for a named value."
            )
        value = None if x.vars else x.value
        if value is not None and not math.isfinite(value):
            raise InvalidInputError(f"{what} must be finite; got {value}")
        expr = x.expr
        if angle and not x.expr.free_symbols:
            expr = exact_angle(value)
        return Input(value, expr, dict(x.params))
    if _is_real_number(x) or (isinstance(x, np.ndarray) and x.shape == ()):
        value = float(x)
        if not math.isfinite(value):
            raise InvalidInputError(f"{what} must be a finite number; got {value}")
        return Input(value, exact_angle(value) if angle else _number_expr(x))
    raise InvalidInputError(
        f"{what} must be a number or a Param (for example 5 * mm or Param('a', 5 * mm)); "
        f"got {x!r}"
    )


def as_point(p, what: str = "point", *, allow_var: bool = False) -> list[Input]:
    """Normalise a 3D point given as a sequence of three coordinates."""
    if isinstance(p, SymValue | str) or not hasattr(p, "__len__") or len(p) != 3:
        raise InvalidInputError(f"{what} must be three coordinates (x, y, z); got {p!r}")
    return [as_input(c, f"{what} coordinate {n}", allow_var=allow_var)
            for c, n in zip(p, "xyz", strict=True)]


# --------------------------------------------------------------------------------------------------
# Math helpers: accept floats or SymValues
# --------------------------------------------------------------------------------------------------


def _math(fn_float, fn_sym):
    name = fn_sym.__name__ if hasattr(fn_sym, "__name__") else str(fn_sym)

    def f(x):
        if isinstance(x, SymValue):
            return SymValue(fn_sym(x.expr), x.params)
        return fn_float(float(x))

    f.__name__ = f.__qualname__ = name
    f.__doc__ = (
        f"``{name}`` of a number, a Param or a coordinate symbol (it stays exact in formulas).\n\n"
        f"Example: ``Q_prime=Q0 * {name}(phi)`` with ``phi`` from :mod:`fieldlab.coords`."
    )
    return f


sqrt = _math(math.sqrt, sympy.sqrt)
sin = _math(math.sin, sympy.sin)
cos = _math(math.cos, sympy.cos)
tan = _math(math.tan, sympy.tan)
atan = _math(math.atan, sympy.atan)
exp = _math(math.exp, sympy.exp)
log = _math(math.log, sympy.log)
#: π that stays exact in formulas (it is still a number: ``float(pi)``).
pi = SymValue(sympy.pi)

__all__ = [
    "Param", "SymValue", "Var", "atan", "cos", "exp", "log", "pi", "sin", "sqrt", "tan",
]
