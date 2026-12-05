"""Infinite straight line with line charge Q′."""

from __future__ import annotations

import numpy as np
import sympy

from fieldlab.physics.electrostatics.sources.base import Source
from fieldlab.physics.geometry import as_vector, unit_vector


class InfiniteLine(Source):
    """An infinitely long straight line with uniform line density ``Q_prime``.

    Example::

        from fieldlab import InfiniteLine, System
        from fieldlab.units import nC, m
        s = System()
        s.add(InfiniteLine(Q_prime=1 * nC / m))            # along z through the origin
        print(s.E(at=(0, 2 * m, 0)))
        print(s.voltage((1 * m, 0, 0), (2 * m, 0, 0)))     # U_AB = Q′/(2πε)·ln(r_B/r_A)

    The field is ``Q′/(2πε·r)`` directed away from the line. The potential has no zero at
    infinity: ask for a voltage, or give the System a ``reference`` point.
    """

    auto_prefix = "Line"
    body = "InfiniteLine"
    infinite = True

    def __init__(self, Q_prime=None, through=(0, 0, 0), direction=(0, 0, 1), *,
                 Q=None, name: str | None = None):
        super().__init__(name)
        # Q is accepted only to explain that an infinite line takes Q_prime.
        self.density = self._charge(Q, Q_prime, density_name="Q_prime", allowed=(),
                                    measure=None, measure_expr=None)
        self.through = as_vector(through, "InfiniteLine through")
        self.direction = unit_vector(as_vector(direction, "InfiniteLine direction"),
                                     "InfiniteLine direction")
        self._use(self.through, self.direction)

    def _perp(self, P):
        rel = P - self.through.num
        return rel - (rel @ self.direction.num)[:, None] * self.direction.num

    def distance(self, P):
        return np.linalg.norm(self._perp(P), axis=1)

    def E_num(self, P, eps):
        perp = self._perp(P)
        r2 = np.einsum("ij,ij->i", perp, perp)
        return (self.density.value / (2 * np.pi * eps) / r2)[:, None] * perp

    def V_num(self, P, eps):
        """Gauge: V = −Q′/(2πε)·ln(r / 1 m)."""
        return -self.density.value / (2 * np.pi * eps) * np.log(self.distance(P))

    def _sym_perp(self, p):
        rel = p - self.through.sym
        return rel - rel.dot(self.direction.sym) * self.direction.sym

    def E_sym(self, p, eps, p_num=None):
        perp = self._sym_perp(p)
        return self.density.expr / (2 * sympy.pi * eps) / sympy.simplify(perp.dot(perp)) * perp

    def V_sym(self, p, eps, p_num=None):
        perp = self._sym_perp(p)
        r = sympy.sqrt(sympy.simplify(perp.dot(perp)))
        return -self.density.expr / (2 * sympy.pi * eps) * sympy.log(r)
