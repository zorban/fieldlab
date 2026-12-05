"""Charged spherical surface (ρ_s), and what spheres and balls share."""

from __future__ import annotations

import numpy as np
import sympy
from scipy.integrate import quad_vec

from fieldlab.coords import ALL as COORDS
from fieldlab.physics.electrostatics.sources.base import QUAD, Source
from fieldlab.physics.electrostatics.sources.ring import ring_field
from fieldlab.physics.geometry import angle_frame, as_vector
from fieldlab.printing import piecewise

SPHERE_COORDS = ("theta", "phi", "x", "y", "z")


class _Spherical(Source):
    """Centre, radius and radial helpers shared by SphereSurface and Ball."""

    def _setup(self, radius, center):
        r = self._scalar(radius, "radius", positive=True)
        self.a, self.a_sym = r.value, r.expr
        self.center = as_vector(center, f"{self.body} center")
        self._use(self.center)
        self.size = self.a

    def _radial(self, P):
        rel = P - self.center.num
        return rel, np.linalg.norm(rel, axis=1)

    def _sym_radial(self, p):
        rel = p - self.center.sym
        return rel, sympy.sqrt(sympy.simplify(rel.dot(rel)))

    def _regions(self, r, inside, outside, p_num, *, inside_closed: bool):
        """The inside or outside formula, or a Piecewise of both when the point has a Var.

        ``inside_closed`` puts the surface r = a in the inside branch (r ≤ a); otherwise the
        branches are r < a and r > a (the field of a charged surface jumps at r = a).
        """
        if p_num is None:
            inside_cond = r <= self.a_sym if inside_closed else r < self.a_sym
            if isinstance(inside, sympy.MatrixBase):
                return sympy.Matrix([piecewise((i, inside_cond), (o, r > self.a_sym))
                                     for i, o in zip(inside, outside, strict=True)])
            return piecewise((inside, inside_cond), (outside, r > self.a_sym))
        r_num = float(np.linalg.norm(np.asarray(p_num) - self.center.num))
        return inside if r_num <= self.a else outside


class SphereSurface(_Spherical):
    """A charged spherical surface of radius ``radius`` with charge ``Q`` or surface density
    ``rho_s``.

    Example::

        from fieldlab import SphereSurface, System, cos
        from fieldlab.coords import theta
        from fieldlab.units import cm, nC, m
        s = System()
        s.add(SphereSurface(5 * cm, Q=1 * nC))                     # uniform
        s.add(SphereSurface(5 * cm, rho_s=2 * nC / m**2 * cos(theta), center=(0.2, 0, 0)))

    Uniform: E = 0 and V = Q/(4π·ε·a) inside; outside, the field and potential of a point
    charge Q at the centre (formula everywhere). ``rho_s`` may depend on ``theta`` (the angle
    from ``axis``), ``phi`` and ``x, y, z``; then the result is numeric. The field is not defined
    on the surface itself, but the potential is.
    """

    auto_prefix = "Sphere"
    body = "SphereSurface"
    singular_V = False

    def __init__(self, radius, Q=None, *, rho_s=None, center=(0, 0, 0), axis=(0, 0, 1),
                 zero_direction=None, name: str | None = None):
        super().__init__(name)
        self._setup(radius, center)
        self.frame = angle_frame(axis, zero_direction, normal_name="SphereSurface axis")
        self.density = self._charge(Q, rho_s, density_name="rho_s", allowed=SPHERE_COORDS,
                                    measure=4 * np.pi * self.a**2,
                                    measure_expr=4 * sympy.pi * self.a_sym**2)

    def singular_message(self, quantity: str) -> str:
        return (f"the {quantity} jumps across a charged surface, so it is not defined on the "
                "sphere surface itself; choose a point just inside or just outside")

    def distance(self, P):
        return np.abs(self._radial(P)[1] - self.a)

    @property
    def Q(self) -> float:
        return self.density.value * 4 * np.pi * self.a**2

    # -- numbers ----------------------------------------------------------------------------------
    def E_num(self, P, eps):
        if not self.density.uniform:
            return self._nonuniform(P, eps, "E")
        rel, r = self._radial(P)
        k = self.Q / (4 * np.pi * eps)
        with np.errstate(divide="ignore", invalid="ignore"):
            outside = k * rel / r[:, None] ** 3
        return np.where((r > self.a)[:, None], outside, 0.0)

    def V_num(self, P, eps):
        if not self.density.uniform:
            return self._nonuniform(P, eps, "V")
        _, r = self._radial(P)
        k = self.Q / (4 * np.pi * eps)
        return k / np.maximum(r, self.a)

    def _nonuniform(self, P, eps, want):
        if self.density.depends_only_on("theta"):
            return self._ring_stack(P, eps, want)
        return self._surface_integral(P, eps, want)

    def _angles(self, P):
        """Cylindrical (ρ vector, ρ, z) about the axis, and the point's own θ and φ."""
        rel = P - self.center.num
        f = self.frame
        z = rel @ f.n
        rho_vec = rel - z[:, None] * f.n
        rho = np.linalg.norm(rho_vec, axis=1)
        theta = np.arctan2(rho, z)
        phi = np.arctan2(rel @ f.e90, rel @ f.e0) % (2 * np.pi)
        return rho_vec, rho, z, theta, phi

    def _ring_stack(self, P, eps, want):
        """A density that depends only on theta: a stack of rings along the axis (design D16)."""
        rho_vec, rho, z, theta, _ = self._angles(P)
        a = self.a
        out = np.zeros((len(P), 2)) if want == "E" else np.zeros(len(P))
        for i in range(len(P)):
            def f(th, rho_p=rho[i], z_p=z[i]):
                st = np.sin(th)
                q = self.density(theta=np.array([th]))[0] * 2 * np.pi * a**2 * st
                er, ez, v = ring_field(rho_p, z_p - a * np.cos(th), a * st, q, eps)
                return np.array([er, ez]) if want == "E" else v

            points = [theta[i]] if 0 < theta[i] < np.pi else None
            out[i] = quad_vec(f, 0.0, np.pi, points=points, **QUAD)[0]
        if want == "V":
            return out
        with np.errstate(invalid="ignore", divide="ignore"):
            rho_hat = np.where(rho[:, None] > 0, rho_vec / rho[:, None], 0.0)
        return out[:, :1] * rho_hat + out[:, 1:] * self.frame.n

    def _surface_integral(self, P, eps, want):
        """A density that depends on phi: a 2D integral over theta and phi."""
        k = 1 / (4 * np.pi * eps)
        _, _, _, theta, azimuth = self._angles(P)
        out = np.zeros((len(P), 3)) if want == "E" else np.zeros(len(P))
        for i, p in enumerate(P):
            def over_theta(th, p=p, az=azimuth[i]):
                def over_phi(phi):
                    pts, coords = self._sphere_coords(np.array([th]), np.array([phi]))
                    dq = self.density(**coords)[0] * self.a**2 * np.sin(th)
                    d = p - pts[0]
                    r = np.sqrt(d @ d)
                    return dq * d / r**3 if want == "E" else np.array(dq / r)

                pts = [az] if 0 < az < 2 * np.pi else None
                return quad_vec(over_phi, 0.0, 2 * np.pi, points=pts, **QUAD)[0]

            points = [theta[i]] if 0 < theta[i] < np.pi else None
            out[i] = k * quad_vec(over_theta, 0.0, np.pi, points=points, **QUAD)[0]
        return out

    # -- formulas ---------------------------------------------------------------------------------
    def E_sym(self, p, eps, p_num=None):
        if not self.density.uniform:
            return None
        rel, r = self._sym_radial(p)
        Q = self.density.expr * 4 * sympy.pi * self.a_sym**2
        outside = Q / (4 * sympy.pi * eps * r**3) * rel
        return self._regions(r, sympy.zeros(3, 1), outside, p_num, inside_closed=False)

    def V_sym(self, p, eps, p_num=None):
        if not self.density.uniform:
            return None
        _, r = self._sym_radial(p)
        Q = self.density.expr * 4 * sympy.pi * self.a_sym**2
        k = Q / (4 * sympy.pi * eps)
        return self._regions(r, k / self.a_sym, k / r, p_num, inside_closed=True)

    # -- charge -----------------------------------------------------------------------------------
    def _sphere_coords(self, theta, phi):
        st = np.sin(theta)
        f = self.frame
        pts = self.center.num + self.a * (
            (st * np.cos(phi))[:, None] * f.e0 + (st * np.sin(phi))[:, None] * f.e90
            + np.cos(theta)[:, None] * f.n)
        return pts, {"theta": theta, "phi": phi, "x": pts[:, 0], "y": pts[:, 1], "z": pts[:, 2]}

    def charge_elements(self, n: int):
        """Gauss–Legendre in cos θ (n nodes) times the trapezoidal rule in φ (2n nodes)."""
        c, w = np.polynomial.legendre.leggauss(n)
        m = 2 * n
        phi = 2 * np.pi * np.arange(m) / m
        C, PHI = np.meshgrid(c, phi, indexing="ij")
        W = np.broadcast_to(w[:, None], C.shape)
        pts, coords = self._sphere_coords(np.arccos(C.ravel()), PHI.ravel())
        dq = self.density(**coords) * W.ravel() * self.a**2 * (2 * np.pi / m)
        return pts, dq

    def _measure(self):
        return 4 * np.pi * self.a**2, 4 * sympy.pi * self.a_sym**2

    def _parametrisation(self):
        return ([(0.0, np.pi), (0.0, 2 * np.pi)],
                lambda th, phi: (self._sphere_coords(th, phi)[1], self.a**2 * np.sin(th)))

    def _parametrisation_sym(self):
        th, phi = COORDS["theta"].expr, COORDS["phi"].expr
        f = self.frame
        q = self.center.sym + self.a_sym * (
            sympy.sin(th) * sympy.cos(phi) * f.e0_s + sympy.sin(th) * sympy.sin(phi) * f.e90_s
            + sympy.cos(th) * f.n_s)
        coords = {"theta": th, "phi": phi, "x": q[0], "y": q[1], "z": q[2]}
        return ([(phi, 0, 2 * sympy.pi), (th, 0, sympy.pi)], coords,
                self.a_sym**2 * sympy.sin(th))
