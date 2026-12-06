"""Circular arc (part of a ring) with line charge Q′."""

from __future__ import annotations

import numpy as np
import sympy

from fieldlab.errors import InvalidInputError
from fieldlab.physics.electrostatics.sources.ring import RING_COORDS, Ring, _Circular

FULL_TOL = 1e-12


class Arc(_Circular):
    """A circular arc between the angles ``angles = (phi1, phi2)``, with charge ``Q`` or line
    density ``Q_prime``. A semi-ring is ``angles=(0, 180 * deg)``.

    Example::

        from fieldlab import Arc, System
        from fieldlab.units import cm, deg, nC, m
        s = System()
        s.add(Arc(5 * cm, angles=(0, 180 * deg), Q_prime=1 * nC / m))
        print(s.E(at=(0, 0, 0)))          # (0, -Q′/(2π·ε·a), 0)

    Angles are measured in the arc's plane from ``zero_direction`` (default: the x axis projected
    onto the plane), counter-clockwise seen from the tip of ``normal``. ``Q_prime`` may depend on
    ``phi`` and ``x, y, z``. V = 0 at infinity. A formula is available on the axis, including the
    centre; off the axis the result is numeric. An arc over 360° is a ring.
    """

    auto_prefix = "Arc"
    body = "Arc"

    def __init__(self, radius, angles, Q=None, *, Q_prime=None, center=(0, 0, 0),
                 normal=(0, 0, 1), zero_direction=None, name: str | None = None):
        super().__init__(name)
        self._setup(radius, center, normal, zero_direction)
        if not (isinstance(angles, tuple | list) and len(angles) == 2):
            raise InvalidInputError("Arc angles must be a pair (phi1, phi2), for example "
                                    "angles=(0, 180 * deg)")
        p1 = self._scalar(angles[0], "angles start", angle=True)
        p2 = self._scalar(angles[1], "angles end", angle=True)
        span = p2.value - p1.value
        if not 0 < span <= 2 * np.pi * (1 + FULL_TOL):
            raise InvalidInputError(
                f"Arc angles ({p1.value:g}, {p2.value:g}) rad must increase by more than 0 and "
                "at most 360° (2π), for example angles=(0, 180 * deg)"
            )
        self.phi1, self.phi2 = p1.value, p2.value
        self.phi1_sym, self.phi2_sym = p1.expr, p2.expr
        self.span = span
        self.span_sym = sympy.simplify(p2.expr - p1.expr)
        self.full = abs(span - 2 * np.pi) <= 2 * np.pi * FULL_TOL
        self.density = self._charge(Q, Q_prime, density_name="Q_prime", allowed=RING_COORDS,
                                    measure=self.a * span, measure_expr=self.a_sym * self.span_sym)
        self._ring = None
        if self.full and self.density.uniform:
            self._ring = Ring(radius, Q_prime=self.density.value, center=center,
                              normal=normal, zero_direction=zero_direction)

    @property
    def vectorised(self) -> bool:
        """Only a full uniform arc (a ring) has a closed-form field off its axis."""
        return self._ring is not None

    # -- geometry ---------------------------------------------------------------------------------
    def _inside(self, azimuth):
        return (azimuth - self.phi1) % (2 * np.pi) <= self.span * (1 + 1e-15)

    def distance(self, P):
        _, rho, z = self._cyl(P)
        on_circle = np.hypot(rho - self.a, z)
        ends = [self.frame.point_at(self.center.num, self.a, phi) for phi in (self.phi1, self.phi2)]
        to_ends = np.minimum(*(np.linalg.norm(P - e, axis=1) for e in ends))
        return np.where(self._inside(self._azimuth(P)), on_circle, to_ends)

    # -- numbers ----------------------------------------------------------------------------------
    def _axis_closed_form(self, z, eps):
        """(E, V) on the axis at height z (uniform charge)."""
        lam, a = self.density.value, self.a
        k = lam / (4 * np.pi * eps)
        R = np.sqrt(a**2 + z**2)
        in_plane = (np.sin(self.phi2) - np.sin(self.phi1)) * self.frame.e0 \
            + (np.cos(self.phi1) - np.cos(self.phi2)) * self.frame.e90
        E = (k * a / R**3)[:, None] * ((z * self.span)[:, None] * self.frame.n - a * in_plane)
        V = k * a * self.span / R
        return E, V

    def _uniform(self, P, eps, want):
        if self._ring is not None:
            return self._ring.E_num(P, eps) if want == "E" else self._ring.V_num(P, eps)
        _, rho, z = self._cyl(P)
        on_axis = rho == 0
        out = np.zeros((len(P), 3)) if want == "E" else np.zeros(len(P))
        if np.any(on_axis):
            E, V = self._axis_closed_form(z[on_axis], eps)
            out[on_axis] = E if want == "E" else V
        off = ~on_axis
        if np.any(off):
            lam = self.density.value
            out[off] = self._phi_integral(P[off], eps, want, self.phi1, self.phi2,
                                          lambda phi: lam)
        return out

    def E_num(self, P, eps):
        if self.density.uniform:
            return self._uniform(P, eps, "E")
        return self._nonuniform(P, eps, "E")

    def V_num(self, P, eps):
        if self.density.uniform:
            return self._uniform(P, eps, "V")
        return self._nonuniform(P, eps, "V")

    def _nonuniform(self, P, eps, want):
        return self._phi_integral(P, eps, want, self.phi1, self.phi2, self._density_at)

    # -- formulas ---------------------------------------------------------------------------------
    def E_sym(self, p, eps, p_num=None):
        if not self.density.uniform:
            return self._axis_sym(p, eps, "E", self.phi1_sym, self.phi2_sym)
        rho_vec, z = self._sym_cyl(p)
        if not self._on_axis(rho_vec):
            return None
        lam, a = self.density.expr, self.a_sym
        R = sympy.sqrt(a**2 + z**2)
        f = self.frame
        in_plane = (sympy.sin(self.phi2_sym) - sympy.sin(self.phi1_sym)) * f.e0_s \
            + (sympy.cos(self.phi1_sym) - sympy.cos(self.phi2_sym)) * f.e90_s
        return lam * a / (4 * sympy.pi * eps * R**3) * (z * self.span_sym * f.n_s - a * in_plane)

    def V_sym(self, p, eps, p_num=None):
        if not self.density.uniform:
            return self._axis_sym(p, eps, "V", self.phi1_sym, self.phi2_sym)
        rho_vec, z = self._sym_cyl(p)
        if not self._on_axis(rho_vec):
            return None
        lam, a = self.density.expr, self.a_sym
        return lam * a * self.span_sym / (4 * sympy.pi * eps * sympy.sqrt(a**2 + z**2))

    def charge_elements(self, n: int):
        """Gauss–Legendre in phi (a part of a circle is not periodic)."""
        t, w = np.polynomial.legendre.leggauss(n)
        phi = self.phi1 + self.span * (t + 1) / 2
        pts, coords = self._circle_coords(phi)
        return pts, self.density(**coords) * w * self.span / 2 * self.a

    def _measure(self):
        return self.a * self.span, self.a_sym * self.span_sym

    def _parametrisation(self):
        return self._phi_parametrisation(self.phi1, self.phi2)

    def _parametrisation_sym(self):
        return self._phi_parametrisation_sym(self.phi1_sym, self.phi2_sym)
