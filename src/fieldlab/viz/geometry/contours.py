"""Equipotential lines in a plane (design D7).

V is sampled on a grid in the plane (nodes near bodies where V is singular are masked), contourpy
finds the lines, and each vertex is then moved onto its level with a few Newton steps along −E
(∇V = −E), so the accuracy does not depend on the grid near charges.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from fieldlab.viz import style

GRID_SECTION = 160
GRID_3D = 120
DEFAULT_LEVELS = 12
NEWTON_STEPS = 3
#: A vertex counts as converged when |V − level| is below this fraction of the level range.
CONVERGED = 1e-4


@dataclass
class ContoursLayer:
    plane: object
    levels: list[float]
    lines: list[tuple[float, np.ndarray]] = field(default_factory=list)   # (level, (K, 3))
    converged: list[np.ndarray] = field(default_factory=list)            # per line, bool (K,)
    labels: list[tuple[np.ndarray, str]] = field(default_factory=list)   # (position, text)
    label_levels: list[float] = field(default_factory=list)              # level of each label
    kind: str = "equipotentials"


def nice_step(x: float) -> float:
    """The 1, 2, 2.5 or 5 × 10ᵏ value nearest to x (on a log scale)."""
    k = math.floor(math.log10(x))
    candidates = [m * 10.0**e for e in (k - 1, k, k + 1) for m in (1, 2, 2.5, 5)]
    return min(candidates, key=lambda c: abs(math.log(c / x)))


def auto_levels(values: np.ndarray, count: int) -> list[float]:
    """Multiples of a nice step between the 5th and 95th percentiles (0 included when the range
    contains it)."""
    v = values[np.isfinite(values)]
    if not len(v):
        return []
    lo, hi = np.percentile(v, [5, 95])
    if hi - lo <= 0:
        return [float(lo)]
    step = nice_step((hi - lo) / count)
    first, last = math.ceil(lo / step), math.floor(hi / step)
    return [round(k * step, 15) for k in range(first, last + 1)]


def plane_grid(region, plane, n: int):
    i, j = plane.in_plane
    u = np.linspace(region.lo[i], region.hi[i], n)
    v = np.linspace(region.lo[j], region.hi[j], n)
    U, W = np.meshgrid(u, v, indexing="xy")          # shape (n_v, n_u) as contourpy expects
    P = np.zeros((U.size, 3))
    P[:, i], P[:, j], P[:, plane.axis] = U.ravel(), W.ravel(), plane.value
    return u, v, P


def equipotentials(sampler, region, plane, *, levels=DEFAULT_LEVELS, labels: bool = False,
                   section: bool = True, referenced: bool = True, avoid=()) -> ContoursLayer:
    """The equipotentials layer. ``referenced`` uses the potential as ``System.V`` gives it;
    otherwise the sources' own gauge (same shapes; for automatic, unlabelled levels). Labels
    keep away from the points in ``avoid`` (where body names are drawn)."""
    import contourpy

    V_of = sampler.V_referenced if referenced else sampler.V
    n = GRID_SECTION if section else GRID_3D
    u, v, P = plane_grid(region, plane, n)
    mask = sampler.singular_distance(P, "V") < sampler.d_min
    values = np.full(len(P), np.nan)
    values[~mask] = V_of(P[~mask])
    Z = np.ma.masked_invalid(values.reshape(len(v), len(u)))
    level_list = (auto_levels(values, levels) if isinstance(levels, int)
                  else [float(x) for x in levels])
    layer = ContoursLayer(plane, level_list)
    if not level_list:
        return layer
    span = (max(level_list) - min(level_list)) or max(abs(level_list[0]), 1e-30)
    gen = contourpy.contour_generator(u, v, Z, line_type="Separate")
    spacing = min(u[1] - u[0], v[1] - v[0])
    i, j = plane.in_plane
    for level in level_list:
        for uv in gen.lines(level):
            if len(uv) < 2:
                continue
            pts = np.zeros((len(uv), 3))
            pts[:, i], pts[:, j], pts[:, plane.axis] = uv[:, 0], uv[:, 1], plane.value
            pts, ok = _newton(V_of, sampler, plane, pts, level, span, 0.1 * spacing)
            far = sampler.singular_distance(pts, "V") >= sampler.d_min
            if far.sum() < 2:
                continue
            layer.lines.append((level, pts))
            layer.converged.append(ok & far)
    if labels:
        _place_labels(layer, sampler, region, [plane.project(np.reshape(a, (1, 3)))[0]
                                                for a in avoid])
    return layer


def _place_labels(layer, sampler, region, avoid):
    """One label per line, at the vertex farthest from the bodies, from labels already placed (so
    labels of nested lines around one charge do not stack on top of each other) and from the
    points in ``avoid``."""
    placed: list[np.ndarray] = list(avoid)
    margin = 0.03 * region.size
    for (level, pts), ok in zip(layer.lines, layer.converged, strict=True):
        inside = region.contains(pts, margin=-margin, axes=layer.plane.in_plane)
        candidates = pts[ok & inside] if np.any(ok & inside) else pts[ok]
        if not len(candidates):
            continue
        score = sampler.body_distance(candidates)
        if placed:
            gap = np.min(np.linalg.norm(candidates[:, None, :] - np.array(placed)[None], axis=2),
                         axis=1)
            score = np.minimum(score, 1.5 * gap)
        best = candidates[int(np.argmax(score))]
        placed.append(best)
        layer.labels.append((best, style.format_si(level, "V")))
        layer.label_levels.append(float(level))


def _newton(V_of, sampler, plane, pts, level, span, max_step):
    """Move vertices onto ``level`` along −E (at most ``max_step`` per step)."""
    P = pts.copy()
    for _ in range(NEWTON_STEPS):
        V = V_of(P)
        E = plane.in_plane_part(sampler.E(P))
        e2 = np.einsum("ij,ij->i", E, E)
        with np.errstate(divide="ignore", invalid="ignore"):
            dP = np.where(e2[:, None] > 0, ((V - level) / e2)[:, None] * E, 0.0)
        step = np.linalg.norm(dP, axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            dP = np.where((step > max_step)[:, None], dP * (max_step / step)[:, None], dP)
        P = P + dP
    ok = np.abs(V_of(P) - level) <= CONVERGED * span
    P = np.where(ok[:, None], P, pts)
    return P, ok
