"""Result objects: a number, a unit and, where available, a formula.

Every calculation returns a :class:`ScalarResult` or a :class:`VectorResult`::

    >>> F = s.force_on(q3)
    >>> print(F)
    F = (0, -8.04e-11, 0) N
    >>> F.y, F.magnitude          # scalar results in newtons
    >>> float(F.y), np.array(F)   # plain numbers

When Params or Vars were used, results also carry a formula in the problem's symbols
(``result.formula``, ``result.latex()``). A result that depends on a free variable ``x`` has no
single number; evaluate it with ``result(x=0.01)`` or ``result(x=np.linspace(...))``.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping

import numpy as np
import sympy

from fieldlab.errors import InvalidInputError
from fieldlab.printing import flatex, fstr, simplify_capped
from fieldlab.symbolic import CONSTANTS, ParamSymbol, VarSymbol

NUMERIC_ONLY_NOTE = "no closed form; numeric value only"

#: Called with a result and its text whenever a result is turned into text; None for nobody. The
#: web page learns from it which printed lines are formulas (change formulas-online, design D1).
on_text: Callable[[Result, str], None] | None = None

#: Evaluator: maps {var name: float or array} to the values (shape (N,) or (N, 3)).
Evaluator = Callable[[Mapping[str, np.ndarray]], np.ndarray]


def format_number(value: float) -> str:
    """3 significant digits in scientific notation; exactly zero prints as 0."""
    if value == 0:
        return "0"
    return f"{value:.2e}"


class Result:
    """Common part of scalar and vector results."""

    def __init__(
        self,
        name: str,
        unit: str,
        value,
        formula=None,
        *,
        numeric_only: bool = False,
        params: Mapping[ParamSymbol, float] | None = None,
        variables: tuple[str, ...] = (),
        evaluator: Evaluator | None = None,
    ):
        self.name = name
        self.unit = unit
        self._value = value
        self.formula = formula
        #: True when Params/Vars were used but some source has no closed form here.
        self.numeric_only = numeric_only
        self.params = dict(params or {})
        #: Names of the free variables (Var) this result depends on.
        self.variables = tuple(variables)
        self._evaluator = evaluator

    # -- numbers ----------------------------------------------------------------------------------
    @property
    def value(self):
        """The number (float or 3-vector) in SI units."""
        if self._value is None:
            raise InvalidInputError(self._missing_values_message())
        return self._value

    def _missing_values_message(self) -> str:
        names = ", ".join(self.variables)
        example = ", ".join(f"{v}=0.01" for v in self.variables)
        return (
            f"{self.name} depends on the free variable(s) {names} and has no single number; "
            f"call it with a value, for example result({example}), "
            f"or with an array of values"
        )

    def __call__(self, **values):
        """Evaluate a result that depends on free variables, e.g. ``E(x=0.01)``.

        Scalars give a numeric result; numpy arrays give an array of values (one per element).
        """
        if not self.variables:
            raise InvalidInputError(f"{self.name} does not depend on any free variable")
        missing = [v for v in self.variables if v not in values]
        extra = [k for k in values if k not in self.variables]
        if missing or extra:
            raise InvalidInputError(
                f"{self.name} depends on {', '.join(self.variables)}; give exactly these, "
                f"for example result({', '.join(f'{v}=0.01' for v in self.variables)})"
            )
        arrays = {k: np.asarray(v, dtype=float) for k, v in values.items()}
        shape = np.broadcast_shapes(*(a.shape for a in arrays.values()))
        flat = {k: np.broadcast_to(a, shape).ravel() for k, a in arrays.items()}
        out = np.asarray(self._evaluator(flat))
        if shape == ():
            return self._numeric(out[0])
        return out.reshape(shape + out.shape[1:])

    def _numeric(self, value):
        raise NotImplementedError

    # -- formulas ---------------------------------------------------------------------------------
    def formula_value(self, **values):
        """Evaluate the formula with every Param (and ε₀) replaced by its value (for checks)."""
        if self.formula is None:
            raise InvalidInputError(f"{self.name} has no formula")
        subs = {**self.params, **CONSTANTS}
        var_syms = {s.name: s for s in self.formula.free_symbols if isinstance(s, VarSymbol)}
        subs.update({var_syms[k]: v for k, v in values.items()})
        return _to_number(self.formula.subs(subs).evalf())

    def latex(self) -> str:
        """The formula as LaTeX (or the number, when there is no formula)."""
        if self.formula is not None:
            return flatex(self.formula)
        return self._latex_number()

    def _latex_number(self) -> str:
        raise NotImplementedError

    def full_latex(self) -> str | None:
        """The whole printed line as LaTeX: name, formula, number and unit.

        None when the line is an explanation in words: no formula and no single number. The braces
        let a long line break only before the number."""
        unit = rf"\mathrm{{{self.unit}}}"
        if self._value is None:
            if self.formula is None:
                return None
            return rf"{{{self.name} = {flatex(self.formula)}}}\;\;[{unit}]"
        number = self._latex_number() + (rf"\,{unit}" if self.unit else "")
        if self.formula is not None:
            return rf"{{{self.name} = {flatex(self.formula)}}} = {{{number}}}"
        note = rf"\;\;\text{{({NUMERIC_ONLY_NOTE})}}" if self.numeric_only else ""
        return f"{{{self.name} = {number}}}{note}"

    def _repr_latex_(self) -> str | None:
        tex = self.full_latex()
        return None if tex is None else f"${tex}$"

    # -- text -------------------------------------------------------------------------------------
    def _number_text(self) -> str:
        raise NotImplementedError

    def __str__(self) -> str:
        text = self._text()
        if on_text is not None:
            on_text(self, text)
        return text

    def _text(self) -> str:
        head = f"{self.name} = "
        if self._value is None:  # depends on a Var
            if self.formula is None:
                names = ", ".join(self.variables)
                call = ", ".join(v + "=..." for v in self.variables)
                return (f"{self.name}({names}): {NUMERIC_ONLY_NOTE}; "
                        f"evaluate it with {self.name}({call})")
            return f"{head}{fstr(self.formula)}  [{self.unit}]"
        number = f"{self._number_text()} {self.unit}".rstrip()
        if self.formula is not None:
            return f"{head}{fstr(self.formula)} = {number}"
        if self.numeric_only:
            return f"{head}{number}  ({NUMERIC_ONLY_NOTE})"
        return head + number

    def __repr__(self) -> str:
        return f"<{type(self).__name__} {self._text()}>"


class ScalarResult(Result):
    """A scalar result (potential, voltage, a component, a magnitude, a charge).

    Example::

        from fieldlab import PointCharge, System
        s = System()
        s.add(PointCharge(1e-9))
        V = s.V(at=(1, 0, 0))
        print(V)                      # V = 8.99e+00 V
        print(float(V), V.unit)       # 8.98755... V
    """

    def _numeric(self, value):
        return ScalarResult(self.name, self.unit, float(value))

    def __float__(self) -> float:
        return float(self.value)

    def __array__(self, dtype=None, copy=None):
        return np.asarray(self.value, dtype=dtype)

    def _number_text(self) -> str:
        return format_number(self._value)

    def _latex_number(self) -> str:
        return _latex_float(self._value)


class VectorResult(Result):
    """A vector result (field, force) with components ``x``, ``y``, ``z`` and ``magnitude``.

    Example::

        import numpy as np
        from fieldlab import PointCharge, System
        s = System()
        s.add(PointCharge(1e-9))
        E = s.E(at=(0, 1, 0))
        print(E)                      # E = (0, 8.99e+00, 0) V/m
        print(E.y, E.magnitude)       # scalar results in V/m
        print(np.array(E))            # a plain numpy array
    """

    def _numeric(self, value):
        return VectorResult(self.name, self.unit, np.asarray(value, dtype=float))

    def __array__(self, dtype=None, copy=None):
        return np.asarray(self.value, dtype=dtype)

    def __iter__(self):
        return iter(self.value)

    def _component_texts(self) -> list[str]:
        v = np.asarray(self._value, dtype=float)
        size = float(np.linalg.norm(v))
        return ["0" if abs(c) <= 1e-9 * size else format_number(c) for c in v]

    def _number_text(self) -> str:
        return "(" + ", ".join(self._component_texts()) + ")"

    def _latex_number(self) -> str:
        v = np.asarray(self._value, dtype=float)
        size = float(np.linalg.norm(v))
        parts = ["0" if abs(c) <= 1e-9 * size else _latex_float(c) for c in v]
        return r"\left(" + ",\\ ".join(parts) + r"\right)"

    def _component(self, index: int, label: str) -> ScalarResult:
        value = None if self._value is None else float(self._value[index])
        formula = None if self.formula is None else self.formula[index]
        evaluator = None
        if self._evaluator is not None:
            def evaluator(values, _i=index):
                return np.asarray(self._evaluator(values))[:, _i]
        return ScalarResult(f"{self.name}_{label}", self.unit, value, formula,
                            numeric_only=self.numeric_only, params=self.params,
                            variables=self.variables, evaluator=evaluator)

    @property
    def x(self) -> ScalarResult:
        return self._component(0, "x")

    @property
    def y(self) -> ScalarResult:
        return self._component(1, "y")

    @property
    def z(self) -> ScalarResult:
        return self._component(2, "z")

    @property
    def magnitude(self) -> ScalarResult:
        value = None if self._value is None else float(np.linalg.norm(self._value))
        formula = None
        if self.formula is not None:
            formula = simplify_capped(sympy.sqrt(sum(c**2 for c in self.formula)))
        evaluator = None
        if self._evaluator is not None:
            def evaluator(values):
                return np.linalg.norm(np.asarray(self._evaluator(values)), axis=-1)
        return ScalarResult(f"|{self.name}|", self.unit, value, formula,
                            numeric_only=self.numeric_only, params=self.params,
                            variables=self.variables, evaluator=evaluator)


def _latex_float(value: float) -> str:
    if value == 0:
        return "0"
    mantissa, exponent = f"{value:.2e}".split("e")
    return rf"{mantissa} \cdot 10^{{{int(exponent)}}}" if int(exponent) else mantissa


def _to_number(expr):
    if isinstance(expr, sympy.MatrixBase):
        return np.array([complex(e).real for e in expr], dtype=float)
    return float(complex(expr).real) if not isinstance(expr, int | float) else float(expr)


__all__ = ["NUMERIC_ONLY_NOTE", "Result", "ScalarResult", "VectorResult", "format_number"]
