"""Very long flat strip with surface charge ρ_s."""

from __future__ import annotations

import numpy as np
import sympy
from scipy.integrate import quad_vec

from fieldlab.errors import InvalidInputError
from fieldlab.physics.electrostatics import symint
from fieldlab.physics.electrostatics.density import EXPRESSION
from fieldlab.physics.electrostatics.kernels import LOG, R2, TAU, kernel_integral
from fieldlab.physics.electrostatics.sources.base import QUAD, Source

AXES = ("x", "y", "z")
FORM = "Strip(rho_s, x=(-a, a), y=-h)"


def _F(tau, w):
    """Antiderivative of ½·ln(τ² + w²) dτ: ½τ·ln(τ²+w²) − τ + w·atan(τ/w) (0·ln 0 = 0)."""
    r2 = tau**2 + w**2
    with np.errstate(divide="ignore", invalid="ignore"):
        log_term = np.where(r2 > 0, 0.5 * tau * np.log(r2), 0.0)
        atan_term = np.where(w != 0, w * np.arctan(tau / w), 0.0)
    return log_term - tau + atan_term


class Strip(Source):
    """An infinitely long flat strip with surface density ``rho_s``.

    Place it with two of the keywords ``x``, ``y``, ``z``: one a range ``(start, end)`` for the
    width, one a single value for the plane it lies in. It is infinitely long along the third
    axis. Example (book problem 123, chapter 4)::

        from fieldlab import Strip, System
        from fieldlab.units import mm, nC, m
        a, h = 5 * mm, 10 * mm
        s = System()
        s.add(Strip(1 * nC / m**2, x=(-a, a), y=-h))   # plane y = -h, -a ≤ x ≤ a, long along z
        print(s.E(at=(0, 0, 0)))

    ``rho_s`` may depend on the width coordinate (``x`` in the example). The potential has no zero
    at infinity: ask for a voltage, or give the System a ``reference`` point. A formula is
    available at every point off the strip (uniform charge).
    """

    auto_prefix = "Strip"
    body = "Strip"
    infinite = True
    singular_V = False

    def __init__(self, rho_s=None, *, x=None, y=None, z=None, Q=None, name: str | None = None):
        super().__init__(name)
        given = {k: v for k, v in zip(AXES, (x, y, z), strict=True) if v is not None}
        ranges = [k for k, v in given.items() if _is_range(v)]
        values = [k for k, v in given.items() if not _is_range(v)]
        if len(given) != 2 or len(ranges) != 1 or len(values) != 1:
            raise InvalidInputError(
                "place a Strip with one coordinate range for its width and one coordinate "
                f"value for its plane, for example {FORM} (width along x, in the plane y = -h, "
                "infinitely long along z)"
            )
        self.width_axis = AXES.index(ranges[0])
        self.plane_axis = AXES.index(values[0])
        self.length_axis = 3 - self.width_axis - self.plane_axis
        start, end = given[ranges[0]]
        u1 = self._scalar(start, f"{ranges[0]} range start")
        u2 = self._scalar(end, f"{ranges[0]} range end")
        if u1.value == u2.value:
            raise InvalidInputError(f"Strip width is empty: {ranges[0]}=({u1.value:g}, "
                                    f"{u2.value:g}); give two different values")
        if u1.value > u2.value:
            u1, u2 = u2, u1
        self.u1, self.u2 = u1.value, u2.value
        self.u1_sym, self.u2_sym = u1.expr, u2.expr
        plane = self._scalar(given[values[0]], f"{values[0]} (plane)")
        self.plane, self.plane_sym = plane.value, plane.expr
        self.size = self.u2 - self.u1
        self.density = self._charge(Q, rho_s, density_name="rho_s", allowed=(ranges[0],),
                                    measure=None, measure_expr=None)

    @property
    def width_name(self) -> str:
        return AXES[self.width_axis]

    def singular_message(self, quantity: str) -> str:
        return (f"the {quantity} jumps across a charged surface, so it is not defined on the "
                "strip itself; choose a point just above or below it")

    # -- geometry ---------------------------------------------------------------------------------
    def _uw(self, P):
        return P[:, self.width_axis], P[:, self.plane_axis] - self.plane

    def _unit(self, axis):
        e = np.zeros(3)
        e[axis] = 1.0
        return e

    def distance(self, P):
        u, w = self._uw(P)
        du = np.maximum(0.0, np.maximum(self.u1 - u, u - self.u2))
        return np.hypot(du, w)

    # -- uniform closed form ----------------------------------------------------------------------
    def _uniform_E(self, P, eps):
        u, w = self._uw(P)
        k = self.density.value / (2 * np.pi * eps)
        Eu = k / 2 * np.log(((u - self.u1) ** 2 + w**2) / ((u - self.u2) ** 2 + w**2))
        with np.errstate(divide="ignore", invalid="ignore"):
            Ew = np.where(w != 0,
                          k * (np.arctan((self.u2 - u) / w) - np.arctan((self.u1 - u) / w)),
                          0.0)
        return Eu[:, None] * self._unit(self.width_axis) + Ew[:, None] * self._unit(self.plane_axis)

    def _uniform_V(self, P, eps):
        """Gauge: V = −ρ_s/(2πε)·∫ ln(distance / 1 m) over the width."""
        u, w = self._uw(P)
        k = self.density.value / (2 * np.pi * eps)
        return -k * (_F(self.u2 - u, w) - _F(self.u1 - u, w))

    def E_num(self, P, eps):
        if self.density.uniform:
            return self._uniform_E(P, eps)
        return self._nonuniform_E(P, eps)

    def V_num(self, P, eps):
        if self.density.uniform:
            return self._uniform_V(P, eps)
        return self._nonuniform_V(P, eps)

    def _nonuniform_E(self, P, eps):
        Euw = self._nonuniform(P, eps, "E")
        return Euw[:, :1] * self._unit(self.width_axis) + Euw[:, 1:] * self._unit(self.plane_axis)

    def _nonuniform_V(self, P, eps):
        return self._nonuniform(P, eps, "V")

    def _nonuniform(self, P, eps, want):
        """1D integral across the width of the infinite-line kernel (design D16): (E_u, E_w) or
        V in the same gauge as the uniform strip."""
        u, w = self._uw(P)
        k = 1 / (2 * np.pi * eps)
        out = np.zeros((len(P), 2)) if want == "E" else np.zeros(len(P))
        for i in range(len(P)):
            def f(t, u_p=u[i], w_p=w[i]):
                lam = self.density(**{self.width_name: np.array([t])})[0]
                du = u_p - t
                r2 = du**2 + w_p**2
                return lam * np.array([du, w_p]) / r2 if want == "E" \
                    else np.array(-0.5 * lam * np.log(r2))

            points = [u[i]] if self.u1 < u[i] < self.u2 else None
            out[i] = k * quad_vec(f, self.u1, self.u2, points=points, **QUAD)[0]
        return out

    def line_elements(self, n: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """The strip as ``n`` parallel infinite lines (Gauss–Legendre nodes across the width).

        Returns a point on each line (N×3), the common direction of the lines (along the
        strip's length) and each line's charge per unit length ``Q′ = ρ_s(u)·w``. Summing the
        lines' fields approximates the strip's field away from it (used for drawing).
        """
        t, w = np.polynomial.legendre.leggauss(n)
        half = (self.u2 - self.u1) / 2
        u = self.u1 + half * (t + 1)
        pts = np.zeros((n, 3))
        pts[:, self.width_axis] = u
        pts[:, self.plane_axis] = self.plane
        q_prime = self.density(**{self.width_name: u}) * w * half
        return pts, self._unit(self.length_axis), q_prime

    # -- formulas ---------------------------------------------------------------------------------
    def _sym_uw(self, p):
        return p[self.width_axis], sympy.simplify(p[self.plane_axis] - self.plane_sym)

    def _nonuniform_sym(self, p, eps, want):
        """Formula for an expression density: integrate over the offset τ = u′ − u across the
        width, with R² = τ² + w² (design D17)."""
        if self.density.kind != EXPRESSION:
            return None
        u, w = self._sym_uw(p)
        lam = self._density_sym({self.width_name: u + TAU})
        lo, hi = self.u1_sym - u, self.u2_sym - u
        k = 1 / (2 * sympy.pi * eps)
        with symint.time_budget():
            if want == "V":
                I = kernel_integral(lam, TAU, w**2, LOG, lo, hi)
                return None if I is None else -k / 2 * I
            Iu = kernel_integral(lam * TAU, TAU, w**2, R2, lo, hi)
            Iw = 0 if w == 0 else kernel_integral(lam, TAU, w**2, R2, lo, hi)
        if Iu is None or Iw is None:
            return None
        E = [sympy.Integer(0)] * 3
        E[self.width_axis] = -k * Iu
        E[self.plane_axis] = k * w * Iw
        return sympy.Matrix(E)

    def E_sym(self, p, eps, p_num=None):
        if not self.density.uniform:
            return self._nonuniform_sym(p, eps, "E")
        u, w = self._sym_uw(p)
        k = self.density.expr / (2 * sympy.pi * eps)
        Eu = k / 2 * sympy.log(((u - self.u1_sym) ** 2 + w**2) / ((u - self.u2_sym) ** 2 + w**2))
        Ew = 0 if w == 0 else k * (sympy.atan((self.u2_sym - u) / w)
                                   - sympy.atan((self.u1_sym - u) / w))
        E = [sympy.Integer(0)] * 3
        E[self.width_axis] = Eu
        E[self.plane_axis] = Ew
        return sympy.Matrix(E)

    def V_sym(self, p, eps, p_num=None):
        if not self.density.uniform:
            return self._nonuniform_sym(p, eps, "V")
        u, w = self._sym_uw(p)

        def F(tau):
            atan_term = 0 if w == 0 else w * sympy.atan(tau / w)
            return tau * sympy.log(tau**2 + w**2) / 2 - tau + atan_term

        k = self.density.expr / (2 * sympy.pi * eps)
        return -k * (F(self.u2_sym - u) - F(self.u1_sym - u))


def _is_range(v) -> bool:
    return isinstance(v, tuple | list) and len(v) == 2
