"""Field-vector arrows on a grid or at given points (design D5; longer-point-arrows D1, D2).

On a grid, arrow length grows linearly with log|E| between the layer's 5th and 95th percentiles,
limited to [L_min, L_max]. At given points, the strongest arrow has the full length and the others
are measured against it (``ratio_scale``). In both, the same normalised value picks the colour.
In a cross-section only the in-plane part of E is drawn.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from fieldlab.viz import style

DEFAULT_DENSITY_3D = 6
DEFAULT_DENSITY_SECTION = 15


@dataclass
class VectorsLayer:
    starts: np.ndarray        # (N, 3) tails [m]
    directions: np.ndarray    # (N, 3) unit vectors
    lengths: np.ndarray       # (N,) [m]
    strength: np.ndarray      # (N,) |E| drawn (in-plane part in a cross-section) [V/m]
    t: np.ndarray             # (N,) normalised log strength in [0, 1] (length and colour)
    out_of_plane: float = 0.0  # largest |E_normal|/|E| (cross-sections)
    tip_length: float | None = None  # [m] arrows' heads are those of an arrow this long (at=)
    kind: str = "vectors"


def grid_points(region, density: int, plane=None) -> tuple[np.ndarray, float]:
    """Cell centres of a regular grid (3D, or 2D in ``plane``) and the cell size [m]."""
    axes = (0, 1, 2) if plane is None else plane.in_plane
    centres = []
    for k in axes:
        step = region.sides[k] / density
        centres.append(region.lo[k] + step * (np.arange(density) + 0.5))
    mesh = np.meshgrid(*centres, indexing="ij")
    P = np.zeros((mesh[0].size, 3))
    for k, values in zip(axes, mesh, strict=True):
        P[:, k] = values.ravel()
    if plane is not None:
        P[:, plane.axis] = plane.value
    cell = min(region.sides[k] / density for k in axes)
    return P, cell


def log_scale(mag: np.ndarray, l_min: float, l_max: float) -> tuple[np.ndarray, np.ndarray]:
    """Lengths linear in log|E| between the 5th and 95th percentiles, and the normalised value."""
    logs = np.log(mag)
    lo, hi = np.percentile(logs, [5, 95]) if len(logs) > 1 else (logs[0], logs[0])
    if hi - lo < 1e-12:
        t = np.full(len(mag), 0.5)
    else:
        t = np.clip((logs - lo) / (hi - lo), 0.0, 1.0)
    return l_min + (l_max - l_min) * t, t


def ratio_scale(mag: np.ndarray, l_max: float) -> tuple[np.ndarray, np.ndarray]:
    """Lengths and normalised values for arrows at given points: the strongest gets ``l_max`` and
    t = 1; the others drop linearly with log10(|E|max / |E|), to POINT_ARROW_MIN_RATIO · l_max
    and t = 0 at POINT_ARROW_DECADES decades weaker, and stay there."""
    ratio_decades = np.log10(mag.max() / mag)
    t = 1.0 - np.clip(ratio_decades / style.POINT_ARROW_DECADES, 0.0, 1.0)
    k = style.POINT_ARROW_MIN_RATIO
    return l_max * (k + (1.0 - k) * t), t


def field_vectors(sampler, region, *, density: int | None = None, at=None, exact_E=None,
                  plane=None) -> VectorsLayer:
    """Arrows of E: on a grid (``at=None``), or at the given points with ``exact_E`` (a function
    returning System.E at an N×3 array)."""
    if at is None:
        n = density or (DEFAULT_DENSITY_3D if plane is None else DEFAULT_DENSITY_SECTION)
        P, cell = grid_points(region, n, plane)
        P = P[sampler.singular_distance(P, "E") >= sampler.d_min]
        E = sampler.E(P)
    else:
        P = np.asarray(at, dtype=float)
        E = exact_E(P)
    out_of_plane = 0.0
    if plane is not None and len(P):
        mag3 = np.linalg.norm(E, axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            ratio = np.where(mag3 > 0, np.abs(E[:, plane.axis]) / mag3, 0.0)
        out_of_plane = float(ratio.max())
        E = plane.in_plane_part(E)
    mag = np.linalg.norm(E, axis=1)
    keep = mag > 0
    P, E, mag = P[keep], E[keep], mag[keep]
    if not len(P):
        empty = np.zeros((0, 3))
        return VectorsLayer(empty, empty, np.zeros(0), np.zeros(0), np.zeros(0), out_of_plane)
    if at is None:
        lengths, t = log_scale(mag, 0.25 * cell, 0.8 * cell)
        tip_length = None
    else:
        lengths, t = ratio_scale(mag, style.POINT_ARROW_LENGTH * region.size)
        tip_length = style.POINT_ARROW_TIP_LENGTH * region.size
    return VectorsLayer(P, E / mag[:, None], lengths, mag, t, out_of_plane, tip_length)
