"""Flat circular disc with surface charge ρ_s."""

from __future__ import annotations

import numpy as np
import sympy
from scipy.integrate import quad_vec

from fieldlab.coords import ALL as COORDS
from fieldlab.physics.electrostatics import symint
from fieldlab.physics.electrostatics.density import EXPRESSION
from fieldlab.physics.electrostatics.kernels import R1, R3, kernel_integral
from fieldlab.physics.electrostatics.sources.base import QUAD
from fieldlab.physics.electrostatics.sources.ring import _Circular, ring_field

DISC_COORDS = ("r", "phi", "x", "y", "z")


class Disc(_Circular):
    """A flat circular disc of radius ``radius`` with charge ``Q`` or surface density ``rho_s``.

    Example::

        from fieldlab import Disc, System
        from fieldlab.units import cm, nC, m
        s = System()
        s.add(Disc(5 * cm, rho_s=1 * nC / m**2))       # in the plane z = 0
        print(s.E(at=(0, 0, 2 * cm)))                  # ρ_s/(2ε)·(1 − z/√(z² + a²))

    ``rho_s`` may depend on ``r`` (distance from the centre), ``phi``, and ``x, y, z``.
    V = 0 at infinity. A formula is available on the axis; off the axis the result is numeric.
    The field is not defined on the disc itself, but the potential is.
    """

    auto_prefix = "Disc"
    body = "Disc"
    _closed_form_numeric = False  # off the axis: quadrature per point

    def __init__(self, radius, Q=None, *, rho_s=None, center=(0, 0, 0), normal=(0, 0, 1),
                 zero_direction=None, name: str | None = None):
        super().__init__(name)
        self._setup(radius, center, normal, zero_direction)
        self.singular_V = False
        self.density = self._charge(Q, rho_s, density_name="rho_s", allowed=DISC_COORDS,
                                    measure=np.pi * self.a**2,
                                    measure_expr=sympy.pi * self.a_sym**2)

    def singular_message(self, quantity: str) -> str:
        return (f"the {quantity} jumps across a charged surface, so it is not defined on the "
                "disc itself; choose a point just above or below it")

    def distance(self, P):
        _, rho, z = self._cyl(P)
        return np.where(rho <= self.a, np.abs(z), np.hypot(rho - self.a, z))

    # -- numbers ----------------------------------------------------------------------------------
    def _ring_stack(self, rho, z, eps, want: str, sigma):
        """E_ρ, E_z (``want="E"``) or V (``want="V"``) as a stack of rings, for a density
        ``sigma(r)`` that depends only on r (closed form on the axis when uniform). E and V are
        integrated separately: on the disc itself the E integrand diverges while V stays
        finite."""
        a = self.a
        n = len(rho)
        out = np.zeros((n, 2)) if want == "E" else np.zeros(n)
        closed = self.density.uniform
        on_axis = (rho == 0) & closed
        if closed:
            s0 = self.density.value
            za = z[on_axis]
            root = np.sqrt(za**2 + a**2)
            if want == "E":
                with np.errstate(divide="ignore", invalid="ignore"):
                    out[on_axis, 1] = s0 / (2 * eps) * np.where(za == 0, 0.0,
                                                                np.sign(za) - za / root)
            else:
                out[on_axis] = s0 / (2 * eps) * (root - np.abs(za))

        for i in np.flatnonzero(~on_axis):
            r_p, z_p = rho[i], z[i]

            def f(rr, r_p=r_p, z_p=z_p):
                er, ez, v = ring_field(r_p, z_p, rr, sigma(rr) * 2 * np.pi * rr, eps)
                return np.array([er, ez]) if want == "E" else v

            points = [r_p] if 0 < r_p < a else None
            out[i] = quad_vec(f, 0.0, a, points=points, **QUAD)[0]
        return out

    def _sigma(self):
        if self.density.uniform:
            value = self.density.value
            return lambda rr: value
        return lambda rr: self.density(r=np.array([rr]))[0]

    def _surface_integral(self, P, eps, want):
        """E or V by a 2D integral over r and phi (a density that depends on direction), with
        breakpoints at the point's own r and phi."""
        k = 1 / (4 * np.pi * eps)
        _, rho, _ = self._cyl(P)
        azimuth = self._azimuth(P)
        out = np.zeros((len(P), 3)) if want == "E" else np.zeros(len(P))
        for i, p in enumerate(P):
            def over_r(rr, p=p, az=azimuth[i]):
                def over_phi(phi):
                    pts, coords = self._circle_coords(np.array([phi]), radius=rr)
                    coords["r"] = np.array([rr])
                    dq = self.density(**coords)[0] * rr
                    d = p - pts[0]
                    r = np.sqrt(d @ d)
                    return dq * d / r**3 if want == "E" else np.array(dq / r)

                pts = [az] if 0 < az < 2 * np.pi else None
                return quad_vec(over_phi, 0.0, 2 * np.pi, points=pts, **QUAD)[0]

            points = [rho[i]] if 0 < rho[i] < self.a else None
            out[i] = k * quad_vec(over_r, 0.0, self.a, points=points, **QUAD)[0]
        return out

    def _to_cartesian(self, P, Er, Ez):
        rho_vec, rho, _ = self._cyl(P)
        with np.errstate(invalid="ignore", divide="ignore"):
            rho_hat = np.where(rho[:, None] > 0, rho_vec / rho[:, None], 0.0)
        return Er[:, None] * rho_hat + Ez[:, None] * self.frame.n

    def _radial_only(self) -> bool:
        return self.density.depends_only_on("r")

    def E_num(self, P, eps):
        if not self._radial_only():
            return self._surface_integral(P, eps, "E")
        _, rho, z = self._cyl(P)
        E = self._ring_stack(rho, z, eps, "E", self._sigma())
        return self._to_cartesian(P, E[:, 0], E[:, 1])

    def V_num(self, P, eps):
        if not self._radial_only():
            return self._surface_integral(P, eps, "V")
        _, rho, z = self._cyl(P)
        return self._ring_stack(rho, z, eps, "V", self._sigma())

    # -- formulas ---------------------------------------------------------------------------------
    def _axis_sym(self, p, eps, want):
        """On-axis formula for an expression density: first over phi, then over r with
        R² = r² + z² (design D17)."""
        if self.density.kind != EXPRESSION:
            return None
        rho_vec, z = self._sym_cyl(p)
        if not self._on_axis(rho_vec):
            return None
        limits, coords, _ = self._parametrisation_sym()
        r, phi = COORDS["r"].expr, COORDS["phi"].expr
        sig = self._density_sym(coords)
        a, f = self.a_sym, self.frame
        k = 1 / (4 * sympy.pi * eps)
        with symint.time_budget():
            B = symint.integrate(sympy.Matrix([sig, sig * sympy.cos(phi), sig * sympy.sin(phi)]),
                                 limits[0])
            if B is None:
                return None
            if want == "V":
                I = kernel_integral(r * B[0], r, z**2, R1, 0, a)
                return None if I is None else k * I
            I = [kernel_integral(r * B[0], r, z**2, R3, 0, a),
                 kernel_integral(r**2 * B[1], r, z**2, R3, 0, a),
                 kernel_integral(r**2 * B[2], r, z**2, R3, 0, a)]
        if any(i is None for i in I):
            return None
        return k * (z * I[0] * f.n_s - I[1] * f.e0_s - I[2] * f.e90_s)

    def E_sym(self, p, eps, p_num=None):
        if not self.density.uniform:
            return self._axis_sym(p, eps, "E")
        rho_vec, z = self._sym_cyl(p)
        if not self._on_axis(rho_vec):
            return None
        sigma, a = self.density.expr, self.a_sym
        Ez = sigma * z / (2 * eps) * (1 / sympy.Abs(z) - 1 / sympy.sqrt(z**2 + a**2))
        return Ez * self.frame.n_s

    def V_sym(self, p, eps, p_num=None):
        if not self.density.uniform:
            return self._axis_sym(p, eps, "V")
        rho_vec, z = self._sym_cyl(p)
        if not self._on_axis(rho_vec):
            return None
        sigma, a = self.density.expr, self.a_sym
        return sigma / (2 * eps) * (sympy.sqrt(z**2 + a**2) - sympy.Abs(z))

    def charge_elements(self, n: int):
        """Gauss–Legendre in r (n nodes) times the trapezoidal rule in phi (2n nodes)."""
        t, w = np.polynomial.legendre.leggauss(n)
        r = self.a * (t + 1) / 2
        wr = w * self.a / 2
        m = 2 * n
        phi = 2 * np.pi * np.arange(m) / m
        R, PHI = np.meshgrid(r, phi, indexing="ij")
        WR = np.broadcast_to(wr[:, None], R.shape)
        pts, coords = self._circle_coords(PHI.ravel(), radius=R.ravel()[:, None])
        coords["r"] = R.ravel()
        dq = self.density(**coords) * WR.ravel() * R.ravel() * (2 * np.pi / m)
        return pts, dq

    def _measure(self):
        return np.pi * self.a**2, sympy.pi * self.a_sym**2

    def _parametrisation(self):
        def at(r, phi):
            coords = self._circle_coords(phi, radius=r[:, None])[1]
            coords["r"] = r
            return coords, r

        return [(0.0, self.a), (0.0, 2 * np.pi)], at

    def _parametrisation_sym(self):
        r, phi = COORDS["r"].expr, COORDS["phi"].expr
        q = self.center.sym + r * (sympy.cos(phi) * self.frame.e0_s
                                   + sympy.sin(phi) * self.frame.e90_s)
        coords = {"r": r, "phi": phi, "x": q[0], "y": q[1], "z": q[2]}
        return [(phi, 0, 2 * sympy.pi), (r, 0, self.a_sym)], coords, r
