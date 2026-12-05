"""Charge densities: uniform, an expression in coordinate symbols, or a Python function (D15).

* uniform: a number or Param (``Q_prime=2 * nC / m``);
* expression: built from :mod:`fieldlab.coords` symbols (``rho0 * r / a``). It has a numeric form
  (lambdified) and a symbolic form (for formulas);
* callable: a Python function whose parameter names are coordinate names (``lambda r: 3 * r**2``).
  Numeric only.
"""

from __future__ import annotations

import inspect
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field

import numpy as np
import sympy

from fieldlab.coords import ALL as COORDS
from fieldlab.errors import InvalidInputError, NotSupportedError
from fieldlab.symbolic import CoordSymbol, ParamSymbol, SymValue, as_input

UNIFORM, EXPRESSION, CALLABLE = "uniform", "expression", "callable"


@dataclass
class Density:
    """A charge density of one of the three kinds."""

    kind: str
    expr: sympy.Expr | None  # formula (uniform and expression kinds)
    params: dict[ParamSymbol, float] = field(default_factory=dict)
    value: float | None = None  # uniform kind
    coords: tuple[str, ...] = ()  # coordinates it depends on
    _func: Callable[..., np.ndarray] | None = None

    @property
    def uniform(self) -> bool:
        return self.kind == UNIFORM

    @property
    def has_formula(self) -> bool:
        """True when a formula can be derived from it (uniform or expression)."""
        return self.kind != CALLABLE

    @property
    def symbolic(self) -> bool:
        """True when it contains Params (so results should carry formulas)."""
        return bool(self.params)

    def depends_only_on(self, *names: str) -> bool:
        return set(self.coords) <= set(names)

    def __call__(self, **coords) -> np.ndarray:
        """Numeric density at the given coordinate arrays (broadcast to a common shape)."""
        arrays = {k: np.asarray(v, dtype=float) for k, v in coords.items()}
        shape = np.broadcast_shapes(*(a.shape for a in arrays.values())) if arrays else ()
        if self.kind == UNIFORM:
            return np.full(shape, self.value)
        args = {k: np.broadcast_to(arrays[k], shape) for k in self.coords}
        return np.broadcast_to(np.asarray(self._func(**args), dtype=float), shape)

    def scaled(self, factor: float, factor_expr: sympy.Expr) -> Density:
        """A uniform density times a factor (used to turn a total charge into a density)."""
        assert self.kind == UNIFORM
        return Density(UNIFORM, sympy.simplify(self.expr * factor_expr), self.params,
                       self.value * factor)


def _coord_error(body: str, what: str, used: Sequence[str], allowed: Sequence[str]):
    if not allowed:
        return InvalidInputError(
            f"{body} accepts only a uniform charge: give {what} as a number or Param"
        )
    return InvalidInputError(
        f"{body}: {what} may only depend on the coordinates {', '.join(allowed)}; "
        f"got {', '.join(used)}"
    )


def _check_coords(body, what, used, allowed, unsupported: Mapping[str, str]):
    bad = [c for c in used if c not in allowed]
    for c in bad:
        if c in unsupported:
            raise NotSupportedError(unsupported[c])
    if bad:
        raise _coord_error(body, what, bad, allowed)


def as_density(
    value,
    *,
    body: str,
    what: str,
    allowed: Sequence[str],
    unsupported: Mapping[str, str] | None = None,
) -> Density:
    """Classify a density argument and check it against the body's allowed coordinates.

    ``unsupported`` maps coordinate names to a NotSupportedError message (for example a ball
    density that depends on theta).
    """
    unsupported = unsupported or {}
    if isinstance(value, SymValue) and value.coords:
        if value.vars:
            raise InvalidInputError(
                f"{body}: {what} cannot contain a free variable (Var); "
                "use coordinate symbols from fieldlab.coords for a density"
            )
        used = sorted(c.name for c in value.coords)
        _check_coords(body, what, used, allowed, unsupported)
        syms = [COORDS[name].expr for name in used]
        numeric_expr = value.expr.subs(value.params)
        func = sympy.lambdify(syms, numeric_expr, modules="numpy")

        def numeric(**kw):
            return func(*(kw[name] for name in used))

        return Density(EXPRESSION, value.expr, dict(value.params), None, tuple(used), numeric)

    if callable(value) and not isinstance(value, SymValue):
        try:
            sig = inspect.signature(value)
        except (TypeError, ValueError) as exc:
            raise InvalidInputError(f"{body}: cannot read the parameters of {what}") from exc
        names = list(sig.parameters)
        unknown = [n for n in names if n not in COORDS]
        if unknown:
            raise _coord_error(body, what, unknown, allowed)
        _check_coords(body, what, names, allowed, unsupported)
        return Density(CALLABLE, None, {}, None, tuple(names), _vectorized(value, names))

    v = as_input(value, what)
    return Density(UNIFORM, v.expr, v.params, v.value)


def _vectorized(func, names):
    """Call ``func`` with arrays; fall back to np.vectorize if it only handles scalars."""
    vec = np.vectorize(func, otypes=[float])
    state = {"use_vec": False}

    def call(**kw):
        args = [kw[n] for n in names]
        if not state["use_vec"]:
            try:
                out = np.asarray(func(*args), dtype=float)
                if out.shape in ((), np.broadcast_shapes(*(np.shape(a) for a in args))):
                    return out
            except Exception:
                pass
            state["use_vec"] = True
        return vec(*args)

    return call


def coord_symbol(name: str) -> CoordSymbol:
    return COORDS[name].expr
