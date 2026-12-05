"""The medium that fills the whole space: air/vacuum or a given relative permittivity."""

from __future__ import annotations

from dataclasses import dataclass, field

import sympy

from fieldlab.errors import InvalidInputError
from fieldlab.symbolic import EPS0, ParamSymbol, as_input
from fieldlab.units import epsilon_0

NAMED_MEDIA = {"air": 1, "vacuum": 1}
ACCEPTED = 'medium="air" (default), medium="vacuum", or eps_r=<number or Param>'


@dataclass(frozen=True)
class Medium:
    """A linear, uniform medium with relative permittivity ``eps_r``."""

    name: str
    eps_r: float
    eps_r_expr: sympy.Expr
    params: dict[ParamSymbol, float] = field(default_factory=dict)

    @property
    def eps(self) -> float:
        """Absolute permittivity ε = ε_r·ε₀ [F/m]."""
        return self.eps_r * epsilon_0

    @property
    def eps_sym(self) -> sympy.Expr:
        """ε as it appears in formulas: ε_r·ε₀ (ε₀ stays a symbol)."""
        return self.eps_r_expr * EPS0

    @classmethod
    def create(cls, medium: str | None = None, eps_r=None) -> Medium:
        if medium is not None and eps_r is not None:
            raise InvalidInputError(f"give either a medium name or eps_r, not both; use {ACCEPTED}")
        if eps_r is not None:
            value = as_input(eps_r, "eps_r")
            if value.value <= 0:
                raise InvalidInputError(
                    f"eps_r must be positive; got {value.value}. Use {ACCEPTED}"
                )
            return cls(f"eps_r={value.value:g}", value.value, value.expr, value.params)
        name = "air" if medium is None else medium
        if not isinstance(name, str) or name.lower() not in NAMED_MEDIA:
            raise InvalidInputError(f"unknown medium {name!r}; use {ACCEPTED}")
        eps_r_value = NAMED_MEDIA[name.lower()]
        return cls(name.lower(), float(eps_r_value), sympy.Integer(eps_r_value))
