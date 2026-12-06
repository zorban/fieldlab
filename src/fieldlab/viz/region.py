"""The region a view shows, cross-section planes, and the unit and ticks of the axes (design D3).

Everything here is in metres and plain numpy; nothing imports manim.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

import numpy as np

from fieldlab.errors import InvalidInputError
from fieldlab.symbolic import as_input

AXES = "xyz"
#: Scene units (Manim) taken by the region's largest side.
SCENE_SIZE = 6.0
#: Each side of an automatic region is at least this fraction of the largest side.
MIN_SIDE = 0.5
#: Margin added on each end of an automatic region, as a fraction of the largest side.
MARGIN = 0.4
#: Half-width of an automatic region when the system has no size (one point, one line) [m].
DEFAULT_HALF_WIDTH = 1.0

PLANE_FORMS = '"z=0", "y = -0.01" (metres) or a pair such as ("y", h)'
_PLANE_RE = re.compile(r"^\s*([xyz])\s*=\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)\s*$")


# -- planes ---------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Plane:
    """A plane perpendicular to a coordinate axis: ``axis`` (0, 1, 2) at ``value`` metres.

    Its two in-plane axes are ``(right, up)`` on screen, kept right-handed:
    z=c → (x, y); y=c → (x, z); x=c → (y, z).
    """

    axis: int
    value: float

    @property
    def name(self) -> str:
        return AXES[self.axis]

    @property
    def in_plane(self) -> tuple[int, int]:
        return {2: (0, 1), 1: (0, 2), 0: (1, 2)}[self.axis]

    @property
    def normal(self) -> np.ndarray:
        n = np.zeros(3)
        n[self.axis] = 1.0
        return n

    def distance(self, P: np.ndarray) -> np.ndarray:
        """Signed distance of each point from the plane."""
        return np.asarray(P, float)[:, self.axis] - self.value

    def project(self, P: np.ndarray) -> np.ndarray:
        """The points moved onto the plane (still 3D)."""
        Q = np.array(P, dtype=float, copy=True)
        Q[:, self.axis] = self.value
        return Q

    def in_plane_part(self, V: np.ndarray) -> np.ndarray:
        """Vectors with their component along the normal removed."""
        W = np.array(V, dtype=float, copy=True)
        W[:, self.axis] = 0.0
        return W

    def __str__(self) -> str:
        return f"{self.name}={self.value:g}"


def parse_plane(spec, what: str = "cross_section") -> Plane:
    """A plane from ``"z=0"`` (metres) or ``("y", h)`` with a number or Param."""
    if isinstance(spec, Plane):
        return spec
    if isinstance(spec, str):
        m = _PLANE_RE.match(spec)
        if m:
            return Plane(AXES.index(m.group(1)), float(m.group(2)))
    elif isinstance(spec, tuple | list) and len(spec) == 2 and spec[0] in tuple(AXES):
        value = as_input(spec[1], f"{what} value").value
        return Plane(AXES.index(spec[0]), float(value))
    raise InvalidInputError(
        f"{what} must be a plane perpendicular to a coordinate axis, written as {PLANE_FORMS}; "
        f"got {spec!r}"
    )


# -- region ---------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Region:
    """A box ``lo``–``hi`` (metres) and its mapping to the scene (one scale on every axis)."""

    lo: np.ndarray
    hi: np.ndarray

    @property
    def center(self) -> np.ndarray:
        return (self.lo + self.hi) / 2

    @property
    def sides(self) -> np.ndarray:
        return self.hi - self.lo

    @property
    def size(self) -> float:
        """The largest side [m]."""
        return float(np.max(self.sides))

    @property
    def diagonal(self) -> float:
        return float(np.linalg.norm(self.sides))

    @property
    def scale(self) -> float:
        """Scene units per metre."""
        return SCENE_SIZE / self.size

    def to_scene(self, P) -> np.ndarray:
        """Points in metres → scene coordinates (the region's centre at the origin)."""
        return (np.asarray(P, dtype=float) - self.center) * self.scale

    def contains(self, P, margin: float = 0.0, axes=(0, 1, 2)) -> np.ndarray:
        """Which points lie inside the region grown by ``margin`` metres (on the given axes)."""
        P = np.atleast_2d(np.asarray(P, dtype=float))
        ax = list(axes)
        return np.all((P[:, ax] >= self.lo[ax] - margin) & (P[:, ax] <= self.hi[ax] + margin),
                      axis=1)

    def ranges_text(self) -> str:
        return ", ".join(f"{a}: {lo:g} … {hi:g} m"
                         for a, lo, hi in zip(AXES, self.lo, self.hi, strict=True))


def explicit_region(spec) -> Region:
    """A region given as ``((x1, x2), (y1, y2), (z1, z2))`` with numbers or Params."""
    if not (isinstance(spec, tuple | list) and len(spec) == 3
            and all(isinstance(r, tuple | list) and len(r) == 2 for r in spec)):
        raise InvalidInputError(
            "region must be three ranges ((x1, x2), (y1, y2), (z1, z2)) in metres, for example "
            f"region=((-a, a), (-a, a), (-a, a)); got {spec!r}"
        )
    lo, hi = np.zeros(3), np.zeros(3)
    for i, (axis, (a, b)) in enumerate(zip(AXES, spec, strict=True)):
        lo[i] = as_input(a, f"region {axis} range start").value
        hi[i] = as_input(b, f"region {axis} range end").value
        if not lo[i] < hi[i]:
            raise InvalidInputError(
                f"region {axis} range ({lo[i]:g}, {hi[i]:g}): the start must be below the end"
            )
    return Region(lo, hi)


def auto_region(points: np.ndarray) -> Region:
    """A region around the given extent points: every side at least half of the largest one,
    with a margin on each end (design D3)."""
    P = np.atleast_2d(np.asarray(points, dtype=float))
    lo, hi = P.min(axis=0), P.max(axis=0)
    center = (lo + hi) / 2
    largest = float(np.max(hi - lo))
    if largest <= 1e-12 * max(1.0, float(np.max(np.abs(center)))):
        half = np.full(3, DEFAULT_HALF_WIDTH)
        return Region(center - half, center + half)
    half = np.maximum((hi - lo) / 2, MIN_SIDE * largest / 2) + MARGIN * largest
    return Region(center - half, center + half)


# -- units and ticks ------------------------------------------------------------------------------
UNITS = (("mm", 1e-3), ("cm", 1e-2), ("m", 1.0))


def choose_unit(size: float) -> tuple[str, float]:
    """The smallest of mm, cm and m in which ``size`` metres is below 100 units."""
    for name, factor in UNITS:
        if size / factor < 100:
            return name, factor
    return UNITS[-1]


def nice_ticks(lo: float, hi: float) -> np.ndarray:
    """Tick values (in the range's own unit) on a 1, 2, 2.5 or 5 × 10ᵏ step: 4–6 of them when
    such a step exists, otherwise the count nearest to 5 (3 or 7, e.g. for ±15)."""
    span = hi - lo
    if span <= 0:
        return np.array([lo])
    best = None
    k0 = math.floor(math.log10(span)) - 2
    for k in range(k0, k0 + 4):
        for m in (1, 2, 2.5, 5):
            step = m * 10.0**k
            first, last = math.ceil(lo / step - 1e-9), math.floor(hi / step + 1e-9)
            count = last - first + 1
            score = (0 if 4 <= count <= 6 else 1, abs(count - 5), m == 2.5)
            if best is None or score < best[0]:
                best = (score, step, first, last)
    _, step, first, last = best
    ticks = np.arange(first, last + 1) * step
    return np.round(ticks, 12)
