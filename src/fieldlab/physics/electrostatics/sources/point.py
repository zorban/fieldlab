"""Point charge."""

from __future__ import annotations

import numpy as np
import sympy

from fieldlab.physics.electrostatics.sources.base import Source
from fieldlab.physics.geometry import as_vector


class PointCharge(Source):
    """A point charge ``Q`` at ``at = (x, y, z)``.

    Example (book problem 4, chapter 1)::

        from fieldlab import PointCharge, System
        from fieldlab.units import m, pC
        a = 0.2 * m
        s = System()
        s.add(PointCharge(20 * pC, at=(-a, 0, 0), name="Q1"))
        s.add(PointCharge(20 * pC, at=(a, 0, 0), name="Q2"))
        q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * a, 0), name="Q3"))
        print(s.force_on(q3))        # F = (0, -8.04e-11, 0) N

    The field and potential follow Coulomb's law, with V = 0 at infinity; a formula is available
    everywhere except at the charge itself.
    """

    auto_prefix = "Q"
    body = "PointCharge"

    def __init__(self, Q, at=(0, 0, 0), *, name: str | None = None):
        super().__init__(name)
        self.density = self._charge(Q, None, density_name="Q", allowed=(), measure=1.0,
                                    measure_expr=sympy.Integer(1))
        self.at = as_vector(at, "PointCharge at")
        self._use(self.at)

    @property
    def Q(self) -> float:
        return self.density.value

    def singular_message(self, quantity: str) -> str:
        return (f"the {quantity} is not defined at a point charge's position; "
                "choose another point")

    def distance(self, P):
        return np.linalg.norm(P - self.at.num, axis=1)

    def E_num(self, P, eps):
        d = P - self.at.num
        r = np.linalg.norm(d, axis=1)[:, None]
        return self.Q / (4 * np.pi * eps) * d / r**3

    def V_num(self, P, eps):
        return self.Q / (4 * np.pi * eps * self.distance(P))

    def E_sym(self, p, eps, p_num=None):
        d = p - self.at.sym
        r = sympy.sqrt(d.dot(d))
        return self.density.expr / (4 * sympy.pi * eps) * d / r**3

    def V_sym(self, p, eps, p_num=None):
        d = p - self.at.sym
        return self.density.expr / (4 * sympy.pi * eps * sympy.sqrt(d.dot(d)))

    def charge_elements(self, n=1):
        return self.at.num.reshape(1, 3), np.array([self.Q])

    def _measure(self):
        return 1.0, sympy.Integer(1)
