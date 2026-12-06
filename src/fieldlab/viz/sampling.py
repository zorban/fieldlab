"""Fast E and V for drawing (design D4): exact where cheap, element sums where slow.

Drawing needs E and V at many thousands of points (grids, field-line steps, contour grids). The
exact numeric path of some sources integrates per point (arcs, discs, non-uniform densities) and
would take minutes. The sampler uses, for each source:

* the exact ``E_num``/``V_num`` when they are closed-form array expressions
  (``source.vectorised``);
* a radial spline table for a ball whose density depends on r;
* sums over the source's charge elements (point charges; parallel infinite lines for a strip),
  at a resolution chosen per point from its distance to the body, so the sum agrees with the
  exact value within 1e-3 wherever drawing happens (farther than ``d_min`` from the body).

Nothing here imports manim, and nothing here knows about drawing: the sampler is just "a vector
field and a scalar field with bodies in them".
"""

from __future__ import annotations

import numpy as np
from scipy.interpolate import CubicSpline

from fieldlab.errors import ReferenceRequiredError
from fieldlab.physics.electrostatics.sources import (
    Arc,
    Ball,
    Disc,
    LineSegment,
    Ring,
    SphereSurface,
    Strip,
)
from fieldlab.physics.electrostatics.system import REFERENCE_MESSAGE
from fieldlab.viz import style

#: A point uses the coarsest element level whose node spacing is at most its distance / this.
SPACING_FACTOR = 3.0
#: Element levels: resolutions n = BASE_LEVEL · 2^k.
BASE_LEVEL = 16
MAX_LEVEL = 2048
#: Memory budget for one node×point block [bytes].
BLOCK_BYTES = 50e6
#: Radial table size for a ball with ρ(r).
BALL_TABLE = 400


def _with_errstate(f):
    def wrapped(*args, **kwargs):
        with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
            return f(*args, **kwargs)
    return wrapped


class _Exact:
    """A source whose own numeric path is fast."""

    def __init__(self, source, eps):
        self.source, self.eps = source, eps

    @_with_errstate
    def E(self, P):
        return self.source.E_num(P, self.eps)

    @_with_errstate
    def V(self, P):
        return self.source.V_num(P, self.eps)


class _BallTable:
    """A ball with ρ(r): exact E_r and V at fixed radii inside, cubic splines between them; the
    point-charge law outside."""

    def __init__(self, ball: Ball, eps):
        self.ball, self.eps = ball, eps
        a = ball.a
        t = np.linspace(0.0, 1.0, BALL_TABLE)
        r = a * (1 - (1 - t) ** 2)          # denser towards the surface
        r[0] = 0.0
        pts = ball.center.num + r[:, None] * np.array([1.0, 0.0, 0.0])
        Er = ball.E_num(pts, eps)[:, 0]
        V = ball.V_num(pts, eps)
        self.Q = 4 * np.pi * eps * a**2 * Er[-1]
        self.Er = CubicSpline(r, Er)
        self.Vin = CubicSpline(r, V)

    @_with_errstate
    def E(self, P):
        rel = P - self.ball.center.num
        r = np.linalg.norm(rel, axis=1)
        a = self.ball.a
        Er = np.where(r <= a, self.Er(np.minimum(r, a)), self.Q / (4 * np.pi * self.eps * r**2))
        return np.where(r[:, None] > 0, Er[:, None] * rel / r[:, None], 0.0)

    @_with_errstate
    def V(self, P):
        r = np.linalg.norm(P - self.ball.center.num, axis=1)
        a = self.ball.a
        return np.where(r <= a, self.Vin(np.minimum(r, a)), self.Q / (4 * np.pi * self.eps * r))


def _spacing(source, n: int) -> float:
    """The largest distance between neighbouring charge elements at resolution ``n`` [m]."""
    if isinstance(source, LineSegment):
        return np.pi / 2 * source.length / n
    if isinstance(source, Arc):
        return np.pi / 2 * source.a * source.span / n
    if isinstance(source, Ring):
        return 2 * np.pi * source.a / n
    if isinstance(source, Disc | SphereSurface):
        return np.pi * source.a / n
    if isinstance(source, Strip):
        return np.pi / 2 * (source.u2 - source.u1) / n
    raise TypeError(f"no element model for {source!r}")


class _Elements:
    """A source approximated by a sum over its charge elements, at several resolutions."""

    def __init__(self, source, eps, d_min: float):
        self.source, self.eps = source, eps
        self.strip = isinstance(source, Strip)
        self.levels: list[int] = []
        n = BASE_LEVEL
        while True:
            self.levels.append(n)
            if _spacing(source, n) <= d_min / SPACING_FACTOR or n >= MAX_LEVEL:
                break
            n *= 2
        self._cache: dict[int, tuple] = {}

    def _nodes(self, n):
        if n not in self._cache:
            if self.strip:
                pts, direction, q = self.source.line_elements(n)
                self._cache[n] = (pts, q, direction)
            else:
                pts, dq = self.source.charge_elements(n)
                self._cache[n] = (pts, dq, None)
        return self._cache[n]

    def _level_of(self, P):
        d = self.source.distance(P)
        spacing = np.array([_spacing(self.source, n) for n in self.levels])
        # the coarsest level fine enough for each point (the finest if none is)
        ok = spacing[None, :] <= d[:, None] / SPACING_FACTOR
        return np.where(ok.any(axis=1), ok.argmax(axis=1), len(self.levels) - 1)

    def _evaluate(self, P, want):
        out = np.zeros((len(P), 3)) if want == "E" else np.zeros(len(P))
        level = self._level_of(P)
        for k in np.unique(level):
            idx = np.flatnonzero(level == k)
            nodes, q, direction = self._nodes(self.levels[k])
            chunk = max(1, int(BLOCK_BYTES / (24 * len(nodes))))
            for start in range(0, len(idx), chunk):
                sel = idx[start:start + chunk]
                out[sel] = self._kernel(P[sel], nodes, q, direction, want)
        return out

    @_with_errstate
    def _kernel(self, P, nodes, q, direction, want):
        d = P[:, None, :] - nodes[None, :, :]               # (N, M, 3)
        if direction is not None:                            # infinite lines
            d = d - (d @ direction)[..., None] * direction
            r2 = np.einsum("nmk,nmk->nm", d, d)
            if want == "E":
                return np.einsum("nm,nmk->nk", q / r2, d) / (2 * np.pi * self.eps)
            return -(np.log(r2) / 2) @ q / (2 * np.pi * self.eps)
        r2 = np.einsum("nmk,nmk->nm", d, d)
        if want == "E":
            return np.einsum("nm,nmk->nk", q / r2**1.5, d) / (4 * np.pi * self.eps)
        return (1 / np.sqrt(r2)) @ q / (4 * np.pi * self.eps)

    def E(self, P):
        return self._evaluate(P, "E")

    def V(self, P):
        return self._evaluate(P, "V")


class FieldSampler:
    """E and V of a system for drawing, with the distances to its bodies.

    ``d_min`` is the drawing distance: field-dependent graphics are never placed closer than
    this to a body, and the approximations are accurate (1e-3) beyond it.
    """

    def __init__(self, system, region):
        self.system = system
        self.region = region
        self.eps = system.medium.eps
        self.d_min = style.MIN_DISTANCE * region.size
        self.sources = list(system.sources)
        self.parts = [self._part(s) for s in self.sources]
        self.infinite = any(s.infinite for s in self.sources)
        ref = system.reference
        self.reference = None if ref is None else ref.num.reshape(1, 3)

    def _part(self, source):
        if source.vectorised:
            return _Exact(source, self.eps)
        if isinstance(source, Ball):
            return _BallTable(source, self.eps)
        return _Elements(source, self.eps, self.d_min)

    # -- fields -----------------------------------------------------------------------------------
    def E(self, P) -> np.ndarray:
        """The field at an (N, 3) array of points [V/m]."""
        P = np.atleast_2d(np.asarray(P, dtype=float))
        total = np.zeros((len(P), 3))
        for part in self.parts:
            total += part.E(P)
        return total

    def V(self, P) -> np.ndarray:
        """The potential in the sources' own gauge (zero at infinity for finite systems; an
        arbitrary constant with infinite sources). Shapes of equipotentials do not depend on it."""
        P = np.atleast_2d(np.asarray(P, dtype=float))
        total = np.zeros(len(P))
        for part in self.parts:
            total += part.V(P)
        return total

    def V_referenced(self, P) -> np.ndarray:
        """The potential as ``System.V`` gives it (relative to the reference point, if any)."""
        if self.reference is None:
            if self.infinite:
                raise ReferenceRequiredError(REFERENCE_MESSAGE)
            return self.V(P)
        return self.V(P) - self.V(self.reference)[0]

    # -- bodies -----------------------------------------------------------------------------------
    def distances(self, P) -> np.ndarray:
        """(S, N) distance of each point to each body; 0 inside a ball."""
        P = np.atleast_2d(np.asarray(P, dtype=float))
        out = np.empty((len(self.sources), len(P)))
        for i, s in enumerate(self.sources):
            if isinstance(s, Ball):
                out[i] = np.maximum(np.linalg.norm(P - s.center.num, axis=1) - s.a, 0.0)
            else:
                out[i] = s.distance(P)
        return out

    def body_distance(self, P) -> np.ndarray:
        """Distance to the nearest body (balls count as solid)."""
        if not self.sources:
            return np.full(len(np.atleast_2d(P)), np.inf)
        return self.distances(P).min(axis=0)

    def singular_distance(self, P, quantity: str = "E") -> np.ndarray:
        """Distance to the nearest body where ``quantity`` ("E" or "V") is not defined (a ball
        does not count: its field is defined inside)."""
        P = np.atleast_2d(np.asarray(P, dtype=float))
        d = np.full(len(P), np.inf)
        for s in self.sources:
            singular = s.singular_E if quantity == "E" else s.singular_V
            if quantity == "V" and not singular and not isinstance(s, Ball):
                singular = True   # V is finite on a surface charge, but steep: keep away too
            if singular:
                d = np.minimum(d, s.distance(P))
        return d

    def in_plane(self, P, plane) -> tuple[np.ndarray, np.ndarray]:
        """The in-plane part of E at points, and the ratio |E_normal| / |E| at each."""
        E = self.E(P)
        mag = np.linalg.norm(E, axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            ratio = np.where(mag > 0, np.abs(E[:, plane.axis]) / mag, 0.0)
        return plane.in_plane_part(E), ratio
