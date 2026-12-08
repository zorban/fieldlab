"""Seeding and tracing of field lines (design D6).

Lines start at the bodies of one sign (positive, unless the negative charge is larger in
magnitude), with a number per body proportional to its charge, and are traced along E (or −E)
with classic RK4 on the unit field, all lines together. A line stops near a body, outside the
region, at a null point, or when it gets too long. Lines are returned oriented along E.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from fieldlab.physics.electrostatics.sources import Ball, InfiniteLine, PointCharge, Strip
from fieldlab.viz import shapes, style

DEFAULT_COUNT_3D = 16
DEFAULT_COUNT_PLANE = 12
MAX_STEPS = 4000
MAX_VERTICES = 200
#: Simplification tolerance: this fraction of the region, and at most this fraction of the
#: distance to the nearest body.
DECIMATE_TOL = 0.002
DECIMATE_NEAR = 0.02
#: Seeds start this many d_min away from their body.
SEED_DISTANCE = 1.5
#: A point charge is a point: its lines start on the drawn sphere, but never closer to the charge
#: than this many d_min (closer, the drawn field is not accurate enough).
POINT_SEED_DISTANCE = 1.05


@dataclass
class LinesLayer:
    lines: list[np.ndarray] = field(default_factory=list)        # each (K, 3), along E
    arrows: list[tuple[np.ndarray, np.ndarray]] = field(default_factory=list)  # (point, dir)
    starts_at: list[int] = field(default_factory=list)            # body index of each seed
    traced_sign: int = 1                                          # +1 along E, −1 against
    out_of_plane: float = 0.0
    kind: str = "lines"


# -- charges per body -----------------------------------------------------------------------------
def body_charges(source, region) -> tuple[float, float]:
    """(positive part, negative part) of a body's charge; for an infinite body, of its visible
    part."""
    if isinstance(source, PointCharge):
        q = source.Q
        return max(q, 0.0), min(q, 0.0)
    if isinstance(source, InfiniteLine):
        span = shapes.clip_line(source.through.num, source.direction.num, region)
        length = 0.0 if span is None else span[1] - span[0]
        q = source.density.value * length
        return max(q, 0.0), min(q, 0.0)
    if isinstance(source, Strip):
        _, _, qp = source.line_elements(32)
        length = region.sides[source.length_axis]
        return float(np.sum(np.maximum(qp, 0)) * length), float(np.sum(np.minimum(qp, 0)) * length)
    _, dq = source.charge_elements(12 if isinstance(source, Ball) else 48)
    return float(np.sum(np.maximum(dq, 0))), float(np.sum(np.minimum(dq, 0)))


def seed_counts(charges: list[tuple[float, float]], count: int) -> tuple[int, list[int]]:
    """The tracing sign and the number of lines per body."""
    positive = sum(c[0] for c in charges)
    negative = -sum(c[1] for c in charges)
    sign = -1 if negative > positive else 1
    q = np.array([c[0] if sign > 0 else -c[1] for c in charges])
    if q.max() <= 0:
        return sign, [0] * len(charges)
    return sign, [round(float(count * qi / q.max())) for qi in q]


# -- seeds ----------------------------------------------------------------------------------------
def fibonacci_sphere(n: int) -> np.ndarray:
    i = np.arange(n) + 0.5
    z = 1 - 2 * i / n
    r = np.sqrt(1 - z**2)
    phi = np.pi * (1 + 5**0.5) * i
    return np.stack([r * np.cos(phi), r * np.sin(phi), z], axis=1)


def circle_directions(n: int, plane) -> np.ndarray:
    i, j = plane.in_plane
    ang = 2 * np.pi * (np.arange(n) + 0.5) / n
    d = np.zeros((n, 3))
    d[:, i], d[:, j] = np.cos(ang), np.sin(ang)
    return d


def _perpendicular(t: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    t = t / np.linalg.norm(t)
    a = np.array([1.0, 0, 0]) if abs(t[0]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(t, a)
    u /= np.linalg.norm(u)
    return u, np.cross(t, u)


def _stratified(weights: np.ndarray, n: int) -> np.ndarray:
    """Indices of n items picked evenly along the cumulative weight."""
    c = np.cumsum(weights)
    if c[-1] <= 0:
        return np.zeros(0, dtype=int)
    q = (np.arange(n) + 0.5) / n * c[-1]
    return np.minimum(np.searchsorted(c, q), len(weights) - 1)


def _split(n: int, weights: list[float]) -> list[int]:
    """n split in proportion to the weights (largest remainder), summing to n."""
    w = np.asarray(weights, dtype=float)
    exact = n * w / w.sum()
    counts = np.floor(exact).astype(int)
    for i in np.argsort(-(exact - counts))[: n - counts.sum()]:
        counts[i] += 1
    return counts.tolist()


def _candidates(shape, sign, plane, region, n: int, offset: float, *, point_radius=0.0):
    """Seed points and their 'away from the body' direction for one body.

    ``plane`` restricts the seeds to a plane (cross-sections and ``plane=``): then ``shape``
    must already be cut by that plane.
    """
    pts, dirs = [], []
    golden = np.pi * (3 - 5**0.5)
    # gather weighted elements from the primitives
    elements = []   # (position, weight, kind, extra)
    for p in shape.primitives:
        if isinstance(p, shapes.Dot):
            elements.append((p.position, abs(p.value) if sign * p.value > 0 else 0.0, "dot",
                             max(p.radius, point_radius)))
        elif isinstance(p, shapes.SolidBall | shapes.FilledDisc):
            elements.append((p.center, 1.0 if sign * p.value > 0 else 0.0, "ball", p.radius))
        elif isinstance(p, shapes.Polyline):
            P = p.points
            seg_len = np.linalg.norm(np.diff(P, axis=0), axis=1)
            mids = (P[:-1] + P[1:]) / 2
            vals = (p.values[:-1] + p.values[1:]) / 2
            tang = np.diff(P, axis=0)
            for m, v, length, t in zip(mids, vals, seg_len, tang, strict=True):
                w = abs(v) * length * p.opacity if sign * v > 0 else 0.0
                elements.append((m, w, "curve", t))
        elif isinstance(p, shapes.Mesh):
            V, T = p.vertices, p.triangles
            a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
            normal = np.cross(b - a, c - a)
            area = np.linalg.norm(normal, axis=1) / 2
            ops = p.face_opacities()
            for m, v, ar, nrm, op in zip((a + b + c) / 3, p.values, area, normal, ops,
                                         strict=True):
                w = abs(v) * ar * op if sign * v > 0 and ar > 0 else 0.0
                elements.append((m, w, "face", nrm))
    if not elements or n == 0:
        return np.zeros((0, 3)), np.zeros((0, 3))
    dots = [e for e in elements if e[2] in ("dot", "ball")]
    rest = [e for e in elements if e[2] not in ("dot", "ball")]
    if dots:
        # a point charge or a ball: evenly around it. A ring or an arc cut through its axis is
        # several dots: the seeds are split between the charged ones by their weight.
        charged = [e for e in dots if e[1] > 0]
        if not charged:
            return np.zeros((0, 3)), np.zeros((0, 3))
        for (center, _, kind, radius), k in zip(charged, _split(n, [e[1] for e in charged]),
                                                strict=True):
            if k == 0:
                continue
            d = fibonacci_sphere(k) if plane is None else circle_directions(k, plane)
            if kind == "dot":   # on the sphere's surface
                start = max(radius, offset * POINT_SEED_DISTANCE / SEED_DISTANCE)
            else:               # a ball has a real surface: keep away from it
                start = radius + offset
            pts.append(center + start * d)
            dirs.append(d)
        return np.vstack(pts), np.vstack(dirs)
    weights = np.array([e[1] for e in rest])
    for k, idx in enumerate(_stratified(weights, n)):
        m, _, kind, extra = rest[idx]
        if kind == "curve":
            if plane is not None:
                u = np.cross(plane.normal, extra)
                u /= np.linalg.norm(u)
                d = u if k % 2 == 0 else -u
            else:
                u, v = _perpendicular(extra)
                ang = golden * k
                d = np.cos(ang) * u + np.sin(ang) * v
        else:
            nrm = extra / np.linalg.norm(extra)
            d = nrm if k % 2 == 0 else -nrm
        pts.append(m + offset * d)
        dirs.append(d)
    return np.array(pts), np.array(dirs)


def seeds(sampler, region, bodies, sign, counts, *, plane=None, q_max=None):
    """Seed points (and the body index of each) for the given per-body counts."""
    offset = SEED_DISTANCE * sampler.d_min
    all_pts, owners = [], []
    for i, (shape, n) in enumerate(zip(bodies, counts, strict=True)):
        if n <= 0:
            continue
        if plane is not None and shape.faded:
            continue        # does not meet the plane
        radius = 0.0
        if isinstance(shape.source, PointCharge) and q_max:
            radius = style.POINT_CHARGE_RADIUS * region.size * max(
                style.MIN_POINT_RADIUS_RATIO, (abs(shape.source.Q) / q_max) ** (1 / 3))
        pts, dirs = _candidates(shape, sign, plane, region, n, offset, point_radius=radius)
        if not len(pts):
            continue
        # make sure each seed starts on the side where the field leaves (or enters) the body
        E = sampler.E(pts)
        if plane is not None:
            E = plane.in_plane_part(E)
        flip = sign * np.sum(E * dirs, axis=1) < 0
        if np.any(flip):
            alt = pts[flip] - 2 * offset * dirs[flip]
            if not any(isinstance(p, shapes.Dot | shapes.SolidBall | shapes.FilledDisc)
                       for p in shape.primitives):
                pts[flip] = alt
        all_pts.append(pts)
        owners += [i] * len(pts)
    if not all_pts:
        return np.zeros((0, 3)), []
    return np.vstack(all_pts), owners


# -- tracing --------------------------------------------------------------------------------------
def _direction(sampler, P, sign, plane):
    E = sampler.E(P)
    if plane is not None:
        E = plane.in_plane_part(E)
    mag = np.linalg.norm(E, axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        d = np.where(mag[:, None] > 0, sign * E / mag[:, None], 0.0)
    return d, mag


def trace(sampler, region, starts, sign, *, plane=None):
    """Trace lines from ``starts`` along sign·E. Returns a list of (K, 3) polylines."""
    S = region.size
    d_min = sampler.d_min
    n = len(starts)
    lines = [[p.copy()] for p in starts]
    P = np.array(starts, dtype=float)
    travelled = np.zeros(n)
    active = np.ones(n, dtype=bool)
    _, mag0 = _direction(sampler, P, sign, plane)
    null = 1e-9 * (np.median(mag0) if n else 1.0)
    prev_dir = np.zeros((n, 3))
    max_len = 3 * region.diagonal
    margin = 0.02 * S
    axes = (0, 1, 2) if plane is None else plane.in_plane
    own = sampler.distances(P).argmin(axis=0) if len(sampler.sources) else np.zeros(n, int)
    for _ in range(MAX_STEPS):
        idx = np.flatnonzero(active)
        if not len(idx):
            break
        p = P[idx]
        dist_all = sampler.distances(p)
        dist = dist_all.min(axis=0)
        h = np.clip(0.25 * dist, d_min / 4, 0.02 * S)[:, None]
        k1, m1 = _direction(sampler, p, sign, plane)
        k2, _ = _direction(sampler, p + h / 2 * k1, sign, plane)
        k3, _ = _direction(sampler, p + h / 2 * k2, sign, plane)
        k4, _ = _direction(sampler, p + h * k3, sign, plane)
        step = (k1 + 2 * k2 + 2 * k3 + k4) / 6
        new = p + h * step
        # stopping rules
        stop = (m1 < null) | (np.sum(k1 * prev_dir[idx], axis=1) < -0.5)
        new_all = sampler.distances(new)
        not_own = np.ones_like(new_all, dtype=bool)
        # a line's own body counts only once the line has left it
        not_own[own[idx], np.arange(len(idx))] = travelled[idx] >= 2 * d_min
        near = np.where(not_own, new_all, np.inf).min(axis=0) < d_min
        for j, i in enumerate(idx):
            if stop[j]:
                active[i] = False
                continue
            point = new[j]
            if near[j]:
                d_old = dist[j]
                d_new = np.where(not_own[:, j], new_all[:, j], np.inf).min()
                t = 1.0 if d_old <= d_new else np.clip((d_old - d_min) / (d_old - d_new), 0, 1)
                point = p[j] + t * (new[j] - p[j])
                active[i] = False
            lines[i].append(point)
            travelled[i] += np.linalg.norm(point - p[j])
            P[i] = point
            prev_dir[i] = k1[j]
            if not region.contains(point.reshape(1, 3), margin, axes)[0]:
                active[i] = False
            if travelled[i] > max_len:
                active[i] = False
    return [np.array(line) for line in lines]


def decimate(line: np.ndarray, tol) -> np.ndarray:
    """Douglas–Peucker simplification, then at most MAX_VERTICES vertices. ``tol`` is a number
    or one tolerance per vertex (smaller near bodies, where the field turns quickly)."""
    tol = np.broadcast_to(np.asarray(tol, dtype=float), (len(line),))
    if len(line) <= 2:
        return line
    keep = np.zeros(len(line), dtype=bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(line) - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        a, b = line[i], line[j]
        ab = b - a
        L = np.linalg.norm(ab)
        seg = line[i + 1:j] - a
        if L == 0:
            d = np.linalg.norm(seg, axis=1)
        else:
            d = np.linalg.norm(np.cross(seg, ab / L), axis=1)
        k = int(np.argmax(d / tol[i + 1:j]))
        if d[k] > tol[i + 1 + k]:
            keep[i + 1 + k] = True
            stack += [(i, i + 1 + k), (i + 1 + k, j)]
    out = line[keep]
    if len(out) > MAX_VERTICES:
        idx = np.unique(np.linspace(0, len(out) - 1, MAX_VERTICES).round().astype(int))
        out = out[idx]
    return out


def arrow_positions(line: np.ndarray, size: float) -> list[tuple[np.ndarray, np.ndarray]]:
    """Arrowheads at the middle of the line's length, plus one every 40% of the region along
    long lines; each with the line's direction there."""
    seg = np.diff(line, axis=0)
    seg_len = np.linalg.norm(seg, axis=1)
    total = seg_len.sum()
    if total <= 0:
        return []
    s = np.concatenate([[0], np.cumsum(seg_len)])
    marks = [total / 2]
    k = 1
    while total / 2 + k * 0.4 * size < 0.85 * total:
        marks += [total / 2 + k * 0.4 * size, total / 2 - k * 0.4 * size]
        k += 1
    out = []
    for m in sorted(marks):
        i = min(np.searchsorted(s, m) - 1, len(seg) - 1)
        i = max(i, 0)
        t = (m - s[i]) / seg_len[i] if seg_len[i] > 0 else 0.0
        out.append((line[i] + t * seg[i], seg[i] / max(seg_len[i], 1e-300)))
    return out


def field_lines(sampler, region, bodies, *, count=None, plane=None, cut_plane=None,
                q_max=None) -> LinesLayer:
    """The field-lines layer. ``plane`` is the cross-section (2D tracing); ``cut_plane`` limits
    only the seeds to a plane in a 3D view."""
    seed_plane = plane if plane is not None else cut_plane
    count = count or (DEFAULT_COUNT_3D if seed_plane is None else DEFAULT_COUNT_PLANE)
    seed_bodies = bodies
    if cut_plane is not None:
        seed_bodies = [shapes.cut_shape(b, cut_plane, region) for b in bodies]
    # with seeds in a plane, only bodies that meet it can start lines: the sign is chosen
    # among those (a body off the plane would otherwise get all the lines and draw none)
    charges = [body_charges(b.source, region)
               if seed_plane is None or not sb.faded else (0.0, 0.0)
               for b, sb in zip(bodies, seed_bodies, strict=True)]
    sign, counts = seed_counts(charges, count)
    starts, owners = seeds(sampler, region, seed_bodies, sign, counts, plane=seed_plane,
                           q_max=q_max)
    layer = LinesLayer(traced_sign=sign, starts_at=owners)
    if not len(starts):
        return layer
    raw = trace(sampler, region, starts, sign, plane=plane)
    for line in raw:
        if len(line) < 2:
            continue
        if sign < 0:
            line = line[::-1]       # orient along E
        tol = np.minimum(DECIMATE_TOL * region.size,
                         DECIMATE_NEAR * sampler.body_distance(line))
        line = decimate(line, tol)
        layer.lines.append(line)
        layer.arrows += arrow_positions(line, region.size)
    if plane is not None and layer.lines:
        pts = np.vstack(layer.lines)
        E = sampler.E(pts)
        mag = np.linalg.norm(E, axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            ratio = np.where(mag > 0, np.abs(E[:, plane.axis]) / mag, 0.0)
        layer.out_of_plane = float(ratio.max())
    return layer
