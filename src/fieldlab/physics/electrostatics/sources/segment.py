"""Straight line segment with line charge Q′."""

from __future__ import annotations

import numpy as np
import sympy

from fieldlab.coords import ALL as COORDS
from fieldlab.errors import InvalidInputError
from fieldlab.physics.electrostatics import symint
from fieldlab.physics.electrostatics.density import EXPRESSION
from fieldlab.physics.electrostatics.kernels import R1, R3, TAU, kernel_integral
from fieldlab.physics.electrostatics.sources.base import Source
from fieldlab.physics.geometry import as_vector

SEGMENT_COORDS = ("x", "y", "z", "s")


def _r_minus_s(R, s, d2):
    """R − s without cancellation (R = √(s² + d²))."""
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(s > 0, d2 / (R + s), R - s)


def _r_plus_s(R, s, d2):
    """R + s without cancellation."""
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(s < 0, d2 / (R - s), R + s)


class LineSegment(Source):
    """A straight segment from ``start`` to ``end`` with charge ``Q`` or line density ``Q_prime``.

    Example::

        from fieldlab import LineSegment, System
        from fieldlab.units import cm, nC, m
        s = System()
        s.add(LineSegment((-10 * cm, 0, 0), (10 * cm, 0, 0), Q_prime=1 * nC / m))
        print(s.E(at=(0, 5 * cm, 0)))

    ``Q_prime`` may be a function of ``x, y, z`` (global) or ``s`` (distance from ``start``),
    for example ``Q_prime=Q0 * x / a`` with ``x`` from :mod:`fieldlab.coords`.
    V = 0 at infinity. A formula is available at every point off the segment (uniform charge).
    """

    auto_prefix = "Segment"
    body = "LineSegment"

    def __init__(self, start, end, Q=None, *, Q_prime=None, name: str | None = None):
        super().__init__(name)
        self.start = as_vector(start, "LineSegment start")
        self.end = as_vector(end, "LineSegment end")
        self._use(self.start, self.end)
        delta = self.end.num - self.start.num
        self.length = float(np.linalg.norm(delta))
        if self.length == 0:
            raise InvalidInputError("LineSegment start and end are the same point: the "
                                    "segment has zero length")
        self.u = delta / self.length
        delta_s = self.end.sym - self.start.sym
        self.length_sym = sympy.sqrt(delta_s.dot(delta_s))
        if self.start.symbolic or self.end.symbolic:
            self.length_sym = sympy.simplify(self.length_sym)
        self.u_sym = delta_s / self.length_sym
        self.size = self.length
        self.density = self._charge(Q, Q_prime, density_name="Q_prime", allowed=SEGMENT_COORDS,
                                    measure=self.length, measure_expr=self.length_sym)

    # -- geometry ---------------------------------------------------------------------------------
    def _local(self, P):
        """s_A (along u from start), the perpendicular vector and its squared length."""
        rel = P - self.start.num
        s_a = rel @ self.u
        perp = rel - s_a[:, None] * self.u
        return s_a, perp, np.einsum("ij,ij->i", perp, perp)

    def distance(self, P):
        rel = P - self.start.num
        t = np.clip(rel @ self.u, 0.0, self.length)
        return np.linalg.norm(rel - t[:, None] * self.u, axis=1)

    # -- uniform closed form ----------------------------------------------------------------------
    def _uniform_E(self, P, eps):
        k = self.density.value / (4 * np.pi * eps)
        s_a, perp, d2 = self._local(P)
        s_b = s_a - self.length
        R_a, R_b = np.sqrt(s_a**2 + d2), np.sqrt(s_b**2 + d2)
        e_par = k * (1 / R_b - 1 / R_a)
        with np.errstate(divide="ignore", invalid="ignore"):
            beyond_end = 1 / (R_b * (R_b + s_b)) - 1 / (R_a * (R_a + s_a))
            before_start = 1 / (R_a * (R_a - s_a)) - 1 / (R_b * (R_b - s_b))
            beside = (s_a / R_a - s_b / R_b) / d2
        c = np.where(s_b >= 0, beyond_end, np.where(s_a <= 0, before_start, beside))
        c = np.where(d2 == 0, 0.0, c)
        return e_par[:, None] * self.u + (k * c)[:, None] * perp

    def _uniform_V(self, P, eps):
        k = self.density.value / (4 * np.pi * eps)
        s_a, _, d2 = self._local(P)
        s_b = s_a - self.length
        R_a, R_b = np.sqrt(s_a**2 + d2), np.sqrt(s_b**2 + d2)
        num = R_a + R_b + self.length
        den = _r_minus_s(R_a, s_a, d2) + _r_plus_s(R_b, s_b, d2)
        return k * np.log(num / den)

    def E_num(self, P, eps):
        if self.density.uniform:
            return self._uniform_E(P, eps)
        return self._nonuniform_E(P, eps)

    def V_num(self, P, eps):
        if self.density.uniform:
            return self._uniform_V(P, eps)
        return self._nonuniform_V(P, eps)

    def _nonuniform_E(self, P, eps):
        return self._nonuniform(P, eps, "E")

    def _nonuniform_V(self, P, eps):
        return self._nonuniform(P, eps, "V")

    def _nonuniform(self, P, eps, want):
        """1D integral over s, with a breakpoint at the point's projection (design D16)."""
        def curve(s):
            pts, coords = self._coords_at(np.array([s]))
            return pts[0], self.density(**coords)[0]

        s_a = self._local(P)[0]
        return self._curve_integral(P, eps, want, 0.0, self.length, curve, list(s_a))

    # -- formulas ---------------------------------------------------------------------------------
    def _sym_local(self, p):
        rel = p - self.start.sym
        s_a = rel.dot(self.u_sym)
        perp = rel - s_a * self.u_sym
        d2 = sympy.simplify(perp.dot(perp))
        return s_a, perp, d2

    def _nonuniform_sym(self, p, eps, want):
        """Formula for an expression density (design D17): integrate over the offset τ from the
        point's projection, R² = τ² + d²."""
        if self.density.kind != EXPRESSION:
            return None
        s_a, perp, d2 = self._sym_local(p)
        s = s_a + TAU
        q = self.start.sym + s * self.u_sym
        lam = self._density_sym({"s": s, "x": q[0], "y": q[1], "z": q[2]})
        lo, hi = -s_a, self.length_sym - s_a
        k = 1 / (4 * sympy.pi * eps)
        with symint.time_budget():
            if want == "V":
                I = kernel_integral(lam, TAU, d2, R1, lo, hi)
                return None if I is None else k * I
            along = kernel_integral(lam * TAU, TAU, d2, R3, lo, hi)
            across = kernel_integral(lam, TAU, d2, R3, lo, hi) if d2 != 0 else 0
        if along is None or across is None:
            return None
        return k * (across * perp - along * self.u_sym)

    def E_sym(self, p, eps, p_num=None):
        if not self.density.uniform:
            return self._nonuniform_sym(p, eps, "E")
        k = self.density.expr / (4 * sympy.pi * eps)
        s_a, perp, d2 = self._sym_local(p)
        s_b = s_a - self.length_sym
        R_a, R_b = sympy.sqrt(s_a**2 + d2), sympy.sqrt(s_b**2 + d2)
        E = k * (1 / R_b - 1 / R_a) * self.u_sym
        if d2 != 0:
            E += k * (s_a / R_a - s_b / R_b) / d2 * perp
        return E

    def V_sym(self, p, eps, p_num=None):
        if not self.density.uniform:
            return self._nonuniform_sym(p, eps, "V")
        k = self.density.expr / (4 * sympy.pi * eps)
        s_a, _, d2 = self._sym_local(p)
        s_b = s_a - self.length_sym
        R_a, R_b = sympy.sqrt(s_a**2 + d2), sympy.sqrt(s_b**2 + d2)
        L = self.length_sym
        return k * sympy.log((R_a + R_b + L) / (R_a + R_b - L))

    # -- charge -----------------------------------------------------------------------------------
    def _coords_at(self, s):
        """Points at distances ``s`` from the start, and the density coordinates there."""
        pts = self.start.num + s[:, None] * self.u
        return pts, {"s": s, "x": pts[:, 0], "y": pts[:, 1], "z": pts[:, 2]}

    def charge_elements(self, n: int):
        t, w = np.polynomial.legendre.leggauss(n)
        s = self.length * (t + 1) / 2
        pts, coords = self._coords_at(s)
        return pts, self.density(**coords) * w * self.length / 2

    def _measure(self):
        return self.length, self.length_sym

    def _parametrisation(self):
        return [(0.0, self.length)], lambda s: (self._coords_at(s)[1], np.ones_like(s))

    def _parametrisation_sym(self):
        s = COORDS["s"].expr
        q = self.start.sym + s * self.u_sym
        return [(s, 0, self.length_sym)], {"s": s, "x": q[0], "y": q[1], "z": q[2]}, 1
