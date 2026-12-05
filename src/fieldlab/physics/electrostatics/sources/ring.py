"""Circular ring with line charge Q′."""

from __future__ import annotations

import numpy as np
import sympy
from scipy.special import ellipe, ellipkm1

from fieldlab.coords import ALL as COORDS
from fieldlab.physics.electrostatics import symint
from fieldlab.physics.electrostatics.density import EXPRESSION
from fieldlab.physics.electrostatics.sources.base import Source
from fieldlab.physics.geometry import angle_frame, as_vector

RING_COORDS = ("phi", "x", "y", "z")
#: Below this ρ/√(a²+z²) the radial field uses its near-axis series (avoids cancellation).
NEAR_AXIS = 1e-4


def ring_field(rho, z, a, Q, eps):
    """Field (E_ρ, E_z) and potential of a uniform ring of radius ``a`` and total charge ``Q``
    in cylindrical coordinates (ρ from the axis, z along the normal). Vectorised.

    With A = (a+ρ)² + z², B = (a−ρ)² + z², m = 4aρ/A (so 1 − m = B/A):
    V = C·K(m)/√A, E_z = C·z·E(m)/(√A·B), E_ρ = C/(2ρ√A)·[K(m) − E(m)·(a² − ρ² + z²)/B],
    with C = Q/(2π²ε). K is evaluated from 1 − m directly (``ellipkm1``) so it stays accurate
    next to the ring; E_ρ uses its series ρ·(2z² − a²)/(2(a²+z²)^{5/2})·Q/(4πε) near the axis.
    """
    rho, z = np.broadcast_arrays(np.asarray(rho, float), np.asarray(z, float))
    A = (a + rho) ** 2 + z**2
    B = (a - rho) ** 2 + z**2
    with np.errstate(divide="ignore", invalid="ignore"):
        K = ellipkm1(B / A)
        Em = ellipe(4 * a * rho / A)
        C = Q / (2 * np.pi**2 * eps)
        V = C * K / np.sqrt(A)
        Ez = C * z * Em / (np.sqrt(A) * B)
        Er_elliptic = C / (2 * rho * np.sqrt(A)) * (K - Em * (a**2 - rho**2 + z**2) / B)
    r2 = a**2 + z**2
    Er_series = Q / (4 * np.pi * eps) * rho * (2 * z**2 - a**2) / (2 * r2**2.5)
    near_axis = rho < NEAR_AXIS * np.sqrt(r2)
    Er = np.where(near_axis, Er_series, Er_elliptic)
    return Er, Ez, V


class _Circular(Source):
    """Shared geometry of rings and arcs: centre, radius and the (e0, e90, n) frame."""

    def _setup(self, radius, center, normal, zero_direction):
        self.radius_in = self._scalar(radius, "radius", positive=True)
        self.a = self.radius_in.value
        self.a_sym = self.radius_in.expr
        self.center = as_vector(center, f"{self.body} center")
        self.frame = angle_frame(normal, zero_direction, normal_name=f"{self.body} normal")
        self._use(self.center)
        self.size = self.a

    def _cyl(self, P):
        """(ρ vector, ρ, z) relative to the centre and axis."""
        rel = P - self.center.num
        z = rel @ self.frame.n
        rho_vec = rel - z[:, None] * self.frame.n
        return rho_vec, np.linalg.norm(rho_vec, axis=1), z

    def _sym_cyl(self, p):
        rel = p - self.center.sym
        z = sympy.simplify(rel.dot(self.frame.n_s))
        rho_vec = (rel - z * self.frame.n_s).applyfunc(sympy.simplify)
        return rho_vec, z

    @staticmethod
    def _on_axis(rho_vec) -> bool:
        return all(sympy.simplify(c) == 0 for c in rho_vec)

    def _circle_coords(self, phi, radius=None):
        """Points on the circle of ``radius`` (default: the body's) at angles ``phi``, and the
        density coordinates there."""
        radius = self.a if radius is None else radius
        pts = self.center.num + radius * (np.cos(phi)[:, None] * self.frame.e0
                                          + np.sin(phi)[:, None] * self.frame.e90)
        return pts, {"phi": phi, "x": pts[:, 0], "y": pts[:, 1], "z": pts[:, 2]}

    def _azimuth(self, P):
        rel = P - self.center.num
        return np.arctan2(rel @ self.frame.e90, rel @ self.frame.e0) % (2 * np.pi)

    def _phi_integral(self, P, eps, want, phi1, phi2, line_density):
        """E (``want="E"``) or V at each point by integrating Coulomb's law over the circle
        from ``phi1`` to ``phi2``; ``line_density(phi)`` gives Q′ at angle phi."""
        c, e0, e90 = self.center.num, self.frame.e0, self.frame.e90

        def curve(phi):
            return c + self.a * (np.cos(phi) * e0 + np.sin(phi) * e90), line_density(phi) * self.a

        breaks = []
        for az in self._azimuth(P):
            inside = [x for x in (az, az - 2 * np.pi, az + 2 * np.pi) if phi1 < x < phi2]
            breaks.append(inside[0] if inside else None)
        return self._curve_integral(P, eps, want, phi1, phi2, curve, breaks)

    def _axis_sym(self, p, eps, want, phi1, phi2):
        """On-axis formula for an expression density: the distance to every charge element is
        √(a² + z²), so only ∫Q′dφ, ∫Q′·cos φ dφ and ∫Q′·sin φ dφ are needed (design D17)."""
        if self.density.kind != EXPRESSION:
            return None
        rho_vec, z = self._sym_cyl(p)
        if not self._on_axis(rho_vec):
            return None
        limits, coords, _ = self._phi_parametrisation_sym(phi1, phi2)
        phi = COORDS["phi"].expr
        lam = self._density_sym(coords)
        with symint.time_budget():
            I = symint.integrate(sympy.Matrix([lam, lam * sympy.cos(phi), lam * sympy.sin(phi)]),
                                 *limits)
        if I is None:
            return None
        a, f = self.a_sym, self.frame
        k = 1 / (4 * sympy.pi * eps)
        if want == "V":
            return k * a * I[0] / sympy.sqrt(a**2 + z**2)
        return k * a / (a**2 + z**2) ** sympy.Rational(3, 2) * (
            z * I[0] * f.n_s - a * (I[1] * f.e0_s + I[2] * f.e90_s))

    def _density_at(self, phi):
        """Q′ at one angle (non-uniform densities)."""
        return self.density(**self._circle_coords(np.array([phi]))[1])[0]

    def _phi_parametrisation(self, phi1, phi2):
        return [(phi1, phi2)], lambda phi: (self._circle_coords(phi)[1],
                                            np.full_like(phi, self.a))

    def _phi_parametrisation_sym(self, phi1, phi2):
        phi = COORDS["phi"].expr
        q = self.center.sym + self.a_sym * (sympy.cos(phi) * self.frame.e0_s
                                            + sympy.sin(phi) * self.frame.e90_s)
        return [(phi, phi1, phi2)], {"phi": phi, "x": q[0], "y": q[1], "z": q[2]}, self.a_sym


class Ring(_Circular):
    """A circular ring of radius ``radius`` with charge ``Q`` or line density ``Q_prime``.

    Example::

        from fieldlab import Ring, System
        from fieldlab.units import cm, nC
        s = System()
        s.add(Ring(5 * cm, Q=1 * nC))                  # in the plane z = 0, centred at 0
        print(s.E(at=(0, 0, 3 * cm)))

    ``normal`` sets the ring's plane; ``Q_prime`` may depend on ``phi`` (and ``x, y, z``), with
    ``phi`` measured from ``zero_direction`` (default: the x axis projected onto the plane).
    V = 0 at infinity. A formula is available on the axis; off the axis the result is numeric.
    """

    auto_prefix = "Ring"
    body = "Ring"

    def __init__(self, radius, Q=None, *, Q_prime=None, center=(0, 0, 0), normal=(0, 0, 1),
                 zero_direction=None, name: str | None = None):
        super().__init__(name)
        self._setup(radius, center, normal, zero_direction)
        self.density = self._charge(Q, Q_prime, density_name="Q_prime", allowed=RING_COORDS,
                                    measure=2 * np.pi * self.a,
                                    measure_expr=2 * sympy.pi * self.a_sym)

    def distance(self, P):
        _, rho, z = self._cyl(P)
        return np.hypot(rho - self.a, z)

    @property
    def Q(self) -> float:
        """Total charge (uniform ring)."""
        return self.density.value * 2 * np.pi * self.a

    def E_num(self, P, eps):
        if not self.density.uniform:
            return self._nonuniform_E(P, eps)
        rho_vec, rho, z = self._cyl(P)
        Er, Ez, _ = ring_field(rho, z, self.a, self.Q, eps)
        with np.errstate(invalid="ignore", divide="ignore"):
            rho_hat = np.where(rho[:, None] > 0, rho_vec / rho[:, None], 0.0)
        return Er[:, None] * rho_hat + Ez[:, None] * self.frame.n

    def V_num(self, P, eps):
        if not self.density.uniform:
            return self._nonuniform_V(P, eps)
        _, rho, z = self._cyl(P)
        return ring_field(rho, z, self.a, self.Q, eps)[2]

    def _nonuniform_E(self, P, eps):
        return self._phi_integral(P, eps, "E", 0.0, 2 * np.pi, self._density_at)

    def _nonuniform_V(self, P, eps):
        return self._phi_integral(P, eps, "V", 0.0, 2 * np.pi, self._density_at)

    def E_sym(self, p, eps, p_num=None):
        if not self.density.uniform:
            return self._axis_sym(p, eps, "E", 0, 2 * sympy.pi)
        rho_vec, z = self._sym_cyl(p)
        if not self._on_axis(rho_vec):
            return None
        Q = self.density.expr * 2 * sympy.pi * self.a_sym
        return Q * z / (4 * sympy.pi * eps * (self.a_sym**2 + z**2) ** sympy.Rational(3, 2)) \
            * self.frame.n_s

    def V_sym(self, p, eps, p_num=None):
        if not self.density.uniform:
            return self._axis_sym(p, eps, "V", 0, 2 * sympy.pi)
        rho_vec, z = self._sym_cyl(p)
        if not self._on_axis(rho_vec):
            return None
        Q = self.density.expr * 2 * sympy.pi * self.a_sym
        return Q / (4 * sympy.pi * eps * sympy.sqrt(self.a_sym**2 + z**2))

    def charge_elements(self, n: int):
        """Trapezoidal rule in phi: spectrally accurate for a periodic integrand."""
        phi = 2 * np.pi * np.arange(n) / n
        pts, coords = self._circle_coords(phi)
        return pts, self.density(**coords) * (2 * np.pi * self.a / n)

    def _measure(self):
        return 2 * np.pi * self.a, 2 * sympy.pi * self.a_sym

    def _parametrisation(self):
        return self._phi_parametrisation(0.0, 2 * np.pi)

    def _parametrisation_sym(self):
        return self._phi_parametrisation_sym(0, 2 * sympy.pi)
