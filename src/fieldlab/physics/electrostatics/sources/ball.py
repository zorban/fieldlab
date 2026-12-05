"""Ball with a volume charge ρ (uniform or depending only on r)."""

from __future__ import annotations

import numpy as np
import sympy
from scipy.integrate import quad

from fieldlab.coords import ALL as COORDS
from fieldlab.physics.electrostatics import symint
from fieldlab.physics.electrostatics.density import EXPRESSION
from fieldlab.physics.electrostatics.sources.sphere import _Spherical

_T = sympy.Symbol("t_", nonnegative=True)
_R = sympy.Symbol("R_", nonnegative=True)

BALL_DIRECTION_MESSAGE = (
    "a Ball density may only depend on r (the distance from the centre) for now; "
    "densities that depend on direction (theta, phi, x, y, z) are not supported yet"
)


class Ball(_Spherical):
    """A ball of radius ``radius`` with charge ``Q`` or volume density ``rho``.

    Example::

        from fieldlab import Ball, Param, System
        from fieldlab.coords import r
        from fieldlab.units import cm, nC, m
        a = Param("a", 5 * cm)
        rho0 = Param("rho0", 1 * nC / m**3)
        ball = Ball(a, rho=rho0 * r / a)
        print(ball.total_charge())            # Q = π·ρ0·a³
        s = System()
        s.add(ball)
        print(s.E(at=(2 * cm, 0, 0)))         # E = ρ0·r²/(4·ε0·a) inside

    ``rho`` is uniform or depends only on ``r``. The field follows from Gauss's law,
    E(r) = Q_enc(r)/(4π·ε·r²), and is defined everywhere (inside, on the surface, outside).
    V = 0 at infinity.
    """

    auto_prefix = "Ball"
    body = "Ball"
    singular_E = False
    singular_V = False

    def __init__(self, radius, Q=None, *, rho=None, center=(0, 0, 0), name: str | None = None):
        super().__init__(name)
        self._setup(radius, center)
        unsupported = dict.fromkeys(("theta", "phi", "x", "y", "z"), BALL_DIRECTION_MESSAGE)
        self.density = self._charge(Q, rho, density_name="rho", allowed=("r",),
                                    measure=4 / 3 * np.pi * self.a**3,
                                    measure_expr=sympy.Rational(4, 3) * sympy.pi * self.a_sym**3,
                                    unsupported=unsupported)

    def distance(self, P):
        return np.abs(self._radial(P)[1] - self.a)

    @property
    def Q(self) -> float:
        return self.density.value * 4 / 3 * np.pi * self.a**3

    # -- numbers ----------------------------------------------------------------------------------
    def E_num(self, P, eps):
        if not self.density.uniform:
            return self._nonuniform(P, eps, "E")
        rel, r = self._radial(P)
        k = self.Q / (4 * np.pi * eps)
        with np.errstate(divide="ignore", invalid="ignore"):
            factor = np.where(r <= self.a, k / self.a**3, k / r**3)
        return factor[:, None] * rel

    def V_num(self, P, eps):
        if not self.density.uniform:
            return self._nonuniform(P, eps, "V")
        _, r = self._radial(P)
        k = self.Q / (4 * np.pi * eps)
        with np.errstate(divide="ignore"):
            return np.where(r <= self.a, k * (3 * self.a**2 - r**2) / (2 * self.a**3), k / r)

    def _rho(self, t):
        return self.density(r=np.array([t]))[0]

    def _moment(self, n: int, lo: float, hi: float) -> float:
        """∫ ρ(t)·t^n dt from lo to hi."""
        if hi <= lo:
            return 0.0
        return quad(lambda t: self._rho(t) * t**n, lo, hi, epsabs=0.0, epsrel=1e-11,
                    limit=200)[0]

    def _nonuniform(self, P, eps, want):
        """Gauss's law with Q_enc(r) = 4π∫ρ t² dt (design D16). Inside, V(r) =
        (1/ε)·[(1/r)·∫₀^r ρ t² dt + ∫_r^a ρ t dt]; outside, the point-charge potential."""
        rel, r = self._radial(P)
        a = self.a
        out = np.zeros((len(P), 3)) if want == "E" else np.zeros(len(P))
        Q_total = 4 * np.pi * self._moment(2, 0.0, a)
        for i, ri in enumerate(r):
            Q_enc = Q_total if ri >= a else 4 * np.pi * self._moment(2, 0.0, ri)
            if want == "E":
                if ri > 0:
                    out[i] = Q_enc / (4 * np.pi * eps * ri**3) * rel[i]
            elif ri >= a:
                out[i] = Q_total / (4 * np.pi * eps * ri)
            else:
                inner = Q_enc / (4 * np.pi * ri) if ri > 0 else 0.0
                out[i] = (inner + self._moment(1, ri, a)) / eps
        return out

    # -- formulas ---------------------------------------------------------------------------------
    def _moments_sym(self, want):
        """Q_enc(R)/R³ (``want="E"``), or the moments needed for V, as functions of R (design
        D17); simplified in R first so that they stay finite at the centre."""
        t, R = _T, _R
        rho = self._density_sym({"r": t})
        with symint.time_budget():
            M2 = symint.integrate(rho * t**2, (t, 0, R))
            M1 = symint.integrate(rho * t, (t, 0, R)) if want == "V" else 0
        if M2 is None or M1 is None:
            return None
        return M2, M1

    def _nonuniform_sym(self, p, eps, p_num, want):
        if self.density.kind != EXPRESSION:
            return None
        moments = self._moments_sym(want)
        if moments is None:
            return None
        M2, M1 = moments
        rel, rr = self._sym_radial(p)
        a = self.a_sym
        Q_total = 4 * sympy.pi * M2.subs(_R, a)
        if want == "E":
            factor = sympy.simplify(M2 / _R**3).subs(_R, rr)
            inside = factor / eps * rel
            outside = Q_total / (4 * sympy.pi * eps * rr**3) * rel
        else:
            inside = (sympy.simplify(M2 / _R).subs(_R, rr) + M1.subs(_R, a) - M1.subs(_R, rr)) / eps
            outside = Q_total / (4 * sympy.pi * eps * rr)
        return self._regions(rr, inside, outside, p_num, inside_closed=True)

    def E_sym(self, p, eps, p_num=None):
        if not self.density.uniform:
            return self._nonuniform_sym(p, eps, p_num, "E")
        rel, r = self._sym_radial(p)
        Q, a = self.density.expr * sympy.Rational(4, 3) * sympy.pi * self.a_sym**3, self.a_sym
        k = Q / (4 * sympy.pi * eps)
        return self._regions(r, k / a**3 * rel, k / r**3 * rel, p_num, inside_closed=True)

    def V_sym(self, p, eps, p_num=None):
        if not self.density.uniform:
            return self._nonuniform_sym(p, eps, p_num, "V")
        _, r = self._sym_radial(p)
        Q, a = self.density.expr * sympy.Rational(4, 3) * sympy.pi * self.a_sym**3, self.a_sym
        k = Q / (4 * sympy.pi * eps)
        return self._regions(r, k * (3 * a**2 - r**2) / (2 * a**3), k / r, p_num,
                             inside_closed=True)

    # -- charge -----------------------------------------------------------------------------------
    def charge_elements(self, n: int):
        """Gauss–Legendre in r and cos θ (n nodes each) times the trapezoidal rule in φ (2n)."""
        t, wr = np.polynomial.legendre.leggauss(n)
        r = self.a * (t + 1) / 2
        wr = wr * self.a / 2
        c, wc = np.polynomial.legendre.leggauss(n)
        m = 2 * n
        phi = 2 * np.pi * np.arange(m) / m
        R, C, PHI = np.meshgrid(r, c, phi, indexing="ij")
        W = (wr[:, None, None] * wc[None, :, None]) * np.ones_like(PHI)
        st = np.sqrt(1 - C**2)
        local = np.stack([st * np.cos(PHI), st * np.sin(PHI), C], axis=-1).reshape(-1, 3)
        pts = self.center.num + R.reshape(-1, 1) * local
        dq = self.density(r=R.ravel()) * R.ravel() ** 2 * W.ravel() * (2 * np.pi / m)
        return pts, dq

    def _measure(self):
        return 4 / 3 * np.pi * self.a**3, sympy.Rational(4, 3) * sympy.pi * self.a_sym**3

    def _parametrisation(self):
        return [(0.0, self.a)], lambda r: ({"r": r}, 4 * np.pi * r**2)

    def _parametrisation_sym(self):
        r = COORDS["r"].expr
        return [(r, 0, self.a_sym)], {"r": r}, 4 * sympy.pi * r**2
