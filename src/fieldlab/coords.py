"""Coordinate symbols for writing charge densities as functions.

Use them together with Params, numbers and the math helpers::

    from fieldlab import Ball, LineSegment, Param, SphereSurface, cos
    from fieldlab.coords import r, theta, x

    Ball(a, rho=rho0 * r / a)                        # ρ(r)
    SphereSurface(a, rho_s=rho0 * cos(theta))        # ρ_s(θ)
    LineSegment((0, 0, 0), (a, 0, 0), Q_prime=Q0 * x / a)

Which coordinates a body accepts:

=============  ============================================================
LineSegment    x, y, z (global), s (distance from the start point)
Ring, Arc      phi, x, y, z
Disc           r (distance from the centre), phi, x, y, z
Strip          only the coordinate given as the width range
SphereSurface  theta (angle from the axis), phi, x, y, z
Ball           r (distance from the centre)
=============  ============================================================

``phi`` is measured in the body's plane from its ``zero_direction``, counter-clockwise seen from
the tip of its normal. These symbols are only for densities; for a free variable in an evaluation
point use :func:`fieldlab.Var`.
"""

from fieldlab.symbolic import Coord

x = Coord("x")
y = Coord("y")
z = Coord("z")
s = Coord("s", nonnegative=True)
r = Coord("r", nonnegative=True)
theta = Coord("theta", real=True)
phi = Coord("phi", real=True)

ALL = {"x": x, "y": y, "z": z, "s": s, "r": r, "theta": theta, "phi": phi}

__all__ = ["phi", "r", "s", "theta", "x", "y", "z"]
