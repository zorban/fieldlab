"""The contract every charge source implements (design D5).

A source has a numeric path (vectorised over N×3 point arrays; always used for numbers) and an
optional symbolic path (sympy; used only for formulas, ``None`` where no closed form exists).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable

import numpy as np
import sympy
from scipy.integrate import nquad, quad_vec

from fieldlab.coords import ALL as COORDS
from fieldlab.errors import InvalidInputError, NotSupportedError, SingularPointError
from fieldlab.physics.electrostatics import symint
from fieldlab.physics.electrostatics.density import EXPRESSION, Density, as_density
from fieldlab.printing import simplify_capped
from fieldlab.results import ScalarResult
from fieldlab.symbolic import ParamSymbol, as_input, merge_params

#: Points closer to a point charge or an infinite line than this count as lying on it [m].
ABS_TOL = 1e-12
#: Points closer to a body than this fraction of its size count as lying on it.
REL_TOL = 1e-9
#: Options for the adaptive 1D integrals of non-uniform densities (design D16).
QUAD = dict(epsabs=0.0, epsrel=1e-10, limit=200)
#: A total charge smaller than this fraction of ∫|density| is cancellation noise: reported as 0.
ZERO_CHARGE = 1e-11


class Source(ABC):
    """Base class of every charge source."""

    #: Prefix for automatic names in a System (Q1, Q2, … for point charges).
    auto_prefix = "S"
    #: Body name used in messages.
    body = "Source"
    #: True for bodies that extend to infinity (no zero of potential at infinity).
    infinite = False
    #: True when E is undefined on the body itself (all bodies but the ball).
    singular_E = True
    #: True when V is undefined on the body itself (point, line charges, rings and arcs).
    singular_V = True
    #: Size used for the "on the body" tolerance; None means use ABS_TOL.
    size: float | None = None
    #: True when the uniform-density numeric path is a closed-form array expression.
    _closed_form_numeric = True

    density: Density
    name: str | None

    def __init__(self, name: str | None = None):
        if name is not None and (not isinstance(name, str) or not name):
            raise InvalidInputError(f"name must be a non-empty string; got {name!r}")
        self.name = name
        self._params: dict[ParamSymbol, float] = {}

    # -- inputs -----------------------------------------------------------------------------------
    def _use(self, *inputs) -> None:
        """Record the Params used in this source's definition."""
        dicts = [self._params]
        for item in inputs:
            params = getattr(item, "params", None)
            if params:
                dicts.append(params)
        self._params = merge_params(*dicts)

    def _scalar(self, value, what: str, *, positive: bool = False, angle: bool = False):
        v = as_input(value, f"{self.body} {what}", angle=angle)
        if positive and v.value <= 0:
            raise InvalidInputError(f"{self.body} {what} must be positive; got {v.value:g}")
        self._use(v)
        return v

    def _charge(
        self,
        Q,
        density,
        *,
        density_name: str,
        allowed: tuple[str, ...],
        measure: float | None,
        measure_expr: sympy.Expr | None,
        unsupported: dict[str, str] | None = None,
    ) -> Density:
        """Charge given as total ``Q`` (uniform) or as a density; exactly one of the two.

        ``measure`` is the body's length/area/volume (None for infinite bodies).
        """
        if self.infinite:
            if Q is not None:
                per = "length" if density_name == "Q_prime" else "area"
                raise InvalidInputError(
                    f"an infinite body has infinite total charge: {self.body} takes "
                    f"{density_name} (charge per unit {per}), not Q"
                )
            if density is None:
                raise InvalidInputError(f"{self.body} needs {density_name}")
        elif (Q is None) == (density is None):
            raise InvalidInputError(
                f"{self.body}: give exactly one of Q (total charge) or {density_name} (density)"
            )
        if Q is not None:
            q = as_input(Q, f"{self.body} Q")
            d = Density("uniform", q.expr, q.params, q.value)
            d = d.scaled(1.0 / measure, 1 / measure_expr)
        else:
            d = as_density(density, body=self.body, what=density_name, allowed=allowed,
                           unsupported=unsupported)
        self._use(d)
        return d

    @property
    def params(self) -> dict[ParamSymbol, float]:
        """Params used in this source's definition."""
        return dict(self._params)

    @property
    def symbolic(self) -> bool:
        return bool(self._params)

    @property
    def vectorised(self) -> bool:
        """True when ``E_num``/``V_num`` are closed-form array expressions for this source, so
        evaluating them at many points is fast (drawing uses this; design D4 of first-visuals).
        Sources that integrate numerically per point (arcs, discs, non-uniform densities) are
        not vectorised."""
        return self._closed_form_numeric and self.density.uniform

    # -- singular points --------------------------------------------------------------------------
    def tolerance(self) -> float:
        return ABS_TOL if self.size is None else REL_TOL * self.size

    @abstractmethod
    def distance(self, P: np.ndarray) -> np.ndarray:
        """Distance from each point to the charged set."""

    def singular_message(self, quantity: str) -> str:
        return (f"the {quantity} of a {self.body} is not defined on the {self.body.lower()} "
                "itself; choose a point off the body")

    def check_points(self, P: np.ndarray, quantity: str) -> None:
        """Raise SingularPointError if a point lies on the body where ``quantity`` is undefined."""
        singular = self.singular_E if quantity == "E" else self.singular_V
        if not singular:
            return
        on = self.distance(P) < self.tolerance()
        if np.any(on):
            where = tuple(float(c) for c in P[np.argmax(on)])
            label = self.name or self.body
            raise SingularPointError(
                f"{self.singular_message('field' if quantity == 'E' else 'potential')} "
                f"(point {where} lies on {label})"
            )

    # -- numeric path -----------------------------------------------------------------------------
    @abstractmethod
    def E_num(self, P: np.ndarray, eps: float) -> np.ndarray:
        """Field at N points (N×3 array) in a medium of permittivity ``eps``."""

    @abstractmethod
    def V_num(self, P: np.ndarray, eps: float) -> np.ndarray:
        """Potential at N points (zero at infinity; an arbitrary fixed gauge if infinite)."""

    # -- symbolic path ----------------------------------------------------------------------------
    def E_sym(self, p: sympy.Matrix, eps: sympy.Expr,
              p_num: np.ndarray | None = None) -> sympy.Matrix | None:
        """Field formula at the symbolic point ``p``; None where no closed form exists.

        ``p_num`` is the same point as numbers, or None when it depends on a free variable.
        Sources whose formula differs between regions use it to pick the region, and return a
        piecewise formula when it is None.
        """
        return None

    def V_sym(self, p: sympy.Matrix, eps: sympy.Expr,
              p_num: np.ndarray | None = None) -> sympy.Expr | None:
        """Potential formula at ``p`` (same gauge as V_num); None where no closed form exists."""
        return None

    # -- charge -----------------------------------------------------------------------------------
    def charge_elements(self, n: int) -> tuple[np.ndarray, np.ndarray]:
        """Quadrature nodes on the body and their charges, at resolution ``n`` (finite bodies;
        used for forces). Summing ``dq·f(node)`` approximates ∫ f dQ over the body."""
        raise NotSupportedError(f"forces on a {self.body} are not supported yet")

    def integrate_charge(self, func, *, rtol: float = 1e-8, n0: int = 16, n_max: int = 4096):
        """∫ func(point) dQ over the body, doubling the resolution until it changes by less
        than ``rtol`` (relative). ``func`` maps an (N, 3) array to (N,) or (N, k) values."""
        previous = None
        n = n0
        while True:
            nodes, dq = self.charge_elements(n)
            values = np.asarray(func(nodes))
            total = np.tensordot(dq, values, axes=(0, 0))
            if previous is not None:
                scale = max(float(np.linalg.norm(total)), float(np.linalg.norm(previous)))
                if float(np.linalg.norm(total - previous)) <= rtol * scale or scale == 0:
                    return total
            if n >= n_max:
                return total
            previous = total
            n *= 2

    def total_charge(self) -> ScalarResult:
        """The body's total charge [C] (number, and a formula when available)."""
        if self.infinite:
            raise InvalidInputError(
                f"a {self.body} is infinitely long, so its total charge is infinite; "
                "work with its density instead"
            )
        if self.density.uniform:
            return self._uniform_total_charge(*self._measure())
        return self._nonuniform_total_charge()

    def _measure(self) -> tuple[float, sympy.Expr]:
        """The body's length, area or volume, as a number and as a formula."""
        raise NotSupportedError(f"{self.body} has no total charge")

    def _uniform_total_charge(self, measure: float, measure_expr: sympy.Expr) -> ScalarResult:
        d = self.density
        formula = sympy.simplify(d.expr * measure_expr) if self.symbolic else None
        return ScalarResult("Q", "C", d.value * measure, formula, params=self.params)

    # -- non-uniform densities (design D16, D17) --------------------------------------------------
    def _parametrisation(self) -> tuple[list[tuple[float, float]], Callable]:
        """How the body is swept: the numeric limits of its integration variables, and a function
        ``at(*arrays) -> (density coordinates, jacobian)`` (finite bodies)."""
        raise NotSupportedError(f"{self.body} has no parametrisation")

    def _parametrisation_sym(self) -> tuple[list[tuple], dict[str, sympy.Expr], sympy.Expr]:
        """The same as formulas: sympy limits (innermost first), density coordinates and the
        jacobian, in terms of the coordinate symbols used as integration variables."""
        raise NotSupportedError(f"{self.body} has no parametrisation")

    def _density_sym(self, coords: dict[str, sympy.Expr]) -> sympy.Expr:
        """The density expression with its coordinates replaced by ``coords``."""
        return self.density.expr.xreplace({COORDS[k].expr: v for k, v in coords.items()})

    def _nonuniform_total_charge(self) -> ScalarResult:
        limits, at = self._parametrisation()

        def integrand(*t):
            coords, jac = at(*(np.array([v], dtype=float) for v in t))
            return float(self.density(**coords)[0] * jac[0])

        scale = float(np.sum(np.abs(self.charge_elements(16)[1])))
        opts = {"epsabs": ZERO_CHARGE * scale / 100, "epsrel": 1e-10, "limit": 200}
        value = nquad(integrand, limits, opts=opts)[0]
        if abs(value) <= ZERO_CHARGE * scale:
            value = 0.0

        formula = None
        if self.symbolic and self.density.kind == EXPRESSION:
            limits_s, coords_s, jac_s = self._parametrisation_sym()
            with symint.time_budget():
                formula = symint.integrate(self._density_sym(coords_s) * jac_s, *limits_s)
            if formula is not None:
                formula = simplify_capped(formula)
        numeric_only = self.symbolic and formula is None
        return ScalarResult("Q", "C", value, formula, numeric_only=numeric_only,
                            params=self.params)

    @staticmethod
    def _curve_integral(P, eps, want: str, t1: float, t2: float, curve, breakpoints):
        """E (``want="E"``) or V at each point by integrating Coulomb's law along a curve.

        ``curve(t) -> (q, w)`` gives the point at parameter t and the charge per unit t there;
        ``breakpoints[i]`` is the parameter of the curve point nearest to ``P[i]`` (or None).
        """
        k = 1 / (4 * np.pi * eps)
        out = np.zeros((len(P), 3)) if want == "E" else np.zeros(len(P))
        for i, p in enumerate(P):
            def f(t, p=p):
                q, w = curve(t)
                d = p - q
                r = np.sqrt(d @ d)
                return w * d / r**3 if want == "E" else np.array(w / r)

            b = breakpoints[i]
            points = [b] if b is not None and t1 < b < t2 else None
            out[i] = k * quad_vec(f, t1, t2, points=points, **QUAD)[0]
        return out

    # -- display ----------------------------------------------------------------------------------
    def __repr__(self) -> str:
        label = f" {self.name!r}" if self.name else ""
        return f"<{type(self).__name__}{label}>"

