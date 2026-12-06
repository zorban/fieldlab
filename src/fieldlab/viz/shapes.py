"""Drawable geometry of each charge source: primitives in metres, cuts and projections
(design D9, D10). Nothing here imports manim.

A body is described by a few primitives that carry the local charge density for colouring:

* ``Dot``: a point charge (a sphere in 3D) or the crossing of a curve with a cross-section plane;
* ``Polyline``: a line charge (segment, ring, arc, the visible part of an infinite line);
* ``Mesh``: a surface charge (disc, sphere surface, the visible part of a strip);
* ``SolidBall`` / ``FilledDisc``: a ball, and its cut by a plane.

``value`` is the density (or charge) at a vertex or face, and ``scale`` is ``None`` for a uniform
body (pure red/blue/grey) or the body's largest ``|density|`` for a non-uniform one.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np

from fieldlab.physics.electrostatics.sources import (
    Arc,
    Ball,
    Disc,
    InfiniteLine,
    LineSegment,
    PointCharge,
    Ring,
    SphereSurface,
    Strip,
)
from fieldlab.viz import style
from fieldlab.viz.region import Plane, Region


# -- primitives -----------------------------------------------------------------------------------
@dataclass
class Dot:
    position: np.ndarray
    radius: float
    value: float
    scale: float | None = None
    opacity: float = 1.0


@dataclass
class Polyline:
    points: np.ndarray            # (N, 3)
    values: np.ndarray            # (N,)
    scale: float | None = None
    opacity: float = 1.0
    closed: bool = False


@dataclass
class Mesh:
    vertices: np.ndarray          # (V, 3)
    triangles: np.ndarray         # (T, 3) int
    values: np.ndarray            # (T,)
    scale: float | None = None
    opacities: np.ndarray | None = None   # (T,), default all `opacity`
    opacity: float = 1.0

    def face_opacities(self) -> np.ndarray:
        if self.opacities is None:
            return np.full(len(self.triangles), self.opacity)
        return self.opacities * self.opacity


@dataclass
class SolidBall:
    center: np.ndarray
    radius: float
    value: float
    scale: float | None = None
    opacity: float = 0.5


@dataclass
class FilledDisc:
    """A filled circle lying in a cross-section plane (the cut of a ball)."""

    center: np.ndarray
    radius: float
    plane: Plane
    value: float
    scale: float | None = None
    opacity: float = 0.6


@dataclass
class BodyShape:
    """Everything needed to draw one source."""

    source: object
    name: str
    primitives: list = field(default_factory=list)
    label_anchor: np.ndarray | None = None
    infinite: bool = False
    faded: bool = False


# -- helpers --------------------------------------------------------------------------------------
def _scale(values) -> float | None:
    m = float(np.max(np.abs(values))) if len(values) else 0.0
    return m if m > 0 else None


def _density_scale(source, values):
    """None for a uniform density (pure colours), else max |density|."""
    return None if source.density.uniform else _scale(values)


def clip_line(point, direction, region: Region, grow: float = 0.0) -> tuple[float, float] | None:
    """Parameter range [t0, t1] of ``point + t·direction`` inside the region (slab method)."""
    t0, t1 = -np.inf, np.inf
    lo, hi = region.lo - grow, region.hi + grow
    for k in range(3):
        if abs(direction[k]) < 1e-15:
            if not lo[k] <= point[k] <= hi[k]:
                return None
            continue
        a = (lo[k] - point[k]) / direction[k]
        b = (hi[k] - point[k]) / direction[k]
        t0, t1 = max(t0, min(a, b)), min(t1, max(a, b))
    return (t0, t1) if t1 > t0 else None


def fade_breaks(t0: float, t1: float, fade: float, pieces: int) -> tuple[np.ndarray, np.ndarray]:
    """Breakpoints of a visible range and the opacity of each piece: full in the middle, falling
    to 0 over ``fade`` at each end in ``pieces`` steps."""
    fade = min(fade, (t1 - t0) / 3)
    ends = np.linspace(0, fade, pieces + 1)
    breaks = np.concatenate([t0 + ends, t1 - fade + ends])
    steps = (np.arange(pieces) + 0.5) / pieces
    opacities = np.concatenate([steps, [1.0], steps[::-1]])
    return breaks, opacities


def _circle(center, frame, a, phi):
    return center + a * (np.cos(phi)[:, None] * frame.e0 + np.sin(phi)[:, None] * frame.e90)


def _charge_center(source) -> np.ndarray:
    if isinstance(source, PointCharge):
        return source.at.num.copy()
    pts, dq = source.charge_elements(12 if isinstance(source, Ball) else 64)
    w = np.abs(dq)
    if w.sum() == 0:
        return pts.mean(axis=0)
    return (w[:, None] * pts).sum(axis=0) / w.sum()


def charge_center(source) -> np.ndarray:
    """Σ|dq|·p / Σ|dq| over the body (finite bodies), used as the start of force arrows."""
    return _charge_center(source)


# -- extent and region ----------------------------------------------------------------------------
def _finite_extent(source) -> np.ndarray:
    if isinstance(source, PointCharge):
        return source.at.num.reshape(1, 3)
    if isinstance(source, LineSegment):
        return np.vstack([source.start.num, source.end.num])
    if isinstance(source, Arc):
        phi = np.linspace(source.phi1, source.phi2, 33)
        return _circle(source.center.num, source.frame, source.a, phi)
    if isinstance(source, Ring | Disc):
        phi = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        return _circle(source.center.num, source.frame, source.a, phi)
    if isinstance(source, SphereSurface | Ball):
        return source.center.num + source.a * np.vstack([np.eye(3), -np.eye(3)])
    raise TypeError(source)


def _anchor(source) -> np.ndarray:
    """A representative point of an infinite body."""
    if isinstance(source, InfiniteLine):
        return source.through.num.copy()
    p = np.zeros(3)
    p[source.width_axis] = (source.u1 + source.u2) / 2
    p[source.plane_axis] = source.plane
    return p


def _nearest_points(source, C) -> np.ndarray:
    """The infinite body's points nearest to C (for a strip: both edges at C's length)."""
    if isinstance(source, InfiniteLine):
        d = source.direction.num
        rel = C - source.through.num
        return (source.through.num + (rel @ d) * d).reshape(1, 3)
    pts = np.zeros((2, 3))
    pts[:, source.width_axis] = (source.u1, source.u2)
    pts[:, source.plane_axis] = source.plane
    pts[:, source.length_axis] = C[source.length_axis]
    return pts


def extent_points(sources) -> np.ndarray:
    """Points that the automatic region must contain (design D3)."""
    finite = [s for s in sources if not s.infinite]
    infinite = [s for s in sources if s.infinite]
    pts = [_finite_extent(s) for s in finite]
    if finite:
        C = np.vstack(pts).mean(axis=0)
    else:
        C = np.mean([_anchor(s) for s in infinite], axis=0)
    pts += [_nearest_points(s, C) for s in infinite]
    return np.vstack(pts)


def system_center(sources) -> np.ndarray:
    return extent_points(sources).mean(axis=0)


# -- 3D shapes ------------------------------------------------------------------------------------
def body_shape(source, name: str, region: Region, *, q_max: float | None = None,
               center: np.ndarray | None = None) -> BodyShape:
    """The 3D drawing of a source. ``q_max`` is the largest point-charge |Q| in the view;
    ``center`` is the system's centre (labels are moved away from it)."""
    S = region.size
    center = region.center if center is None else center
    shape = BodyShape(source, name, infinite=source.infinite)

    if isinstance(source, PointCharge):
        ratio = 1.0 if not q_max else max(style.MIN_POINT_RADIUS_RATIO,
                                          (abs(source.Q) / q_max) ** (1 / 3))
        radius = style.POINT_CHARGE_RADIUS * S * ratio
        shape.primitives.append(Dot(source.at.num.copy(), radius, source.Q))
        anchor = source.at.num.copy()
        extra = radius
    elif isinstance(source, LineSegment):
        s = np.linspace(0, source.length, 65)
        pts, coords = source._coords_at(s)
        vals = source.density(**coords)
        shape.primitives.append(Polyline(pts, vals, _density_scale(source, vals)))
        anchor, extra = pts[32], 0.0
    elif isinstance(source, Ring | Arc):
        if isinstance(source, Ring):
            phi = np.linspace(0, 2 * np.pi, 129)
        else:
            phi = np.linspace(source.phi1, source.phi2, 9 + int(120 * source.span / (2 * np.pi)))
        pts, coords = source._circle_coords(phi)
        vals = source.density(**coords)
        shape.primitives.append(Polyline(pts, vals, _density_scale(source, vals),
                                         closed=isinstance(source, Ring)))
        if isinstance(source, Ring):
            anchor = _outermost(pts, center)
        else:
            anchor = pts[len(pts) // 2]
        extra = 0.0
    elif isinstance(source, Disc):
        shape.primitives.append(_disc_mesh(source))
        pts = _circle(source.center.num, source.frame, source.a,
                      np.linspace(0, 2 * np.pi, 64, endpoint=False))
        anchor, extra = _outermost(pts, center), 0.0
    elif isinstance(source, SphereSurface):
        mesh = _sphere_mesh(source)
        mesh.opacity = 0.35
        shape.primitives.append(mesh)
        anchor, extra = _away(source.center.num, center, source.a), 0.0
    elif isinstance(source, Ball):
        if source.density.uniform:
            value, scale = source.density.value, None
        else:
            r = np.linspace(0, source.a, 50)
            rho = source.density(r=r)
            value, scale = float(rho[-1]), _scale(rho)
        shape.primitives.append(SolidBall(source.center.num.copy(), source.a, value, scale))
        anchor, extra = _away(source.center.num, center, source.a), 0.0
    elif isinstance(source, InfiniteLine):
        shape.primitives += _line_pieces(source, region)
        anchor = _nearest_points(source, center)[0]
        extra = 0.0
    elif isinstance(source, Strip):
        mesh = _strip_mesh(source, region)
        if mesh is not None:
            shape.primitives.append(mesh)
        anchor = _nearest_points(source, center)[1]
        extra = 0.0
    else:  # pragma: no cover - every source kind is handled above
        raise TypeError(source)
    shape.label_anchor = label_position(anchor, center, S, extra)
    return shape


def label_position(anchor, center, size, extra=0.0) -> np.ndarray:
    """The anchor moved away from the system's centre by the label offset."""
    d = np.asarray(anchor, float) - center
    n = np.linalg.norm(d)
    u = d / n if n > 1e-12 * size else np.array([0.0, 1.0, 0.0])
    return anchor + u * (style.LABEL_OFFSET * size + extra)


def _outermost(pts, center):
    return pts[np.argmax(np.linalg.norm(pts - center, axis=1))]


def _away(c, center, a):
    d = c - center
    n = np.linalg.norm(d)
    u = d / n if n > 1e-12 else np.array([0.0, 1.0, 0.0])
    return c + a * u


def _disc_mesh(source: Disc, n_r: int = 8, n_phi: int = 48) -> Mesh:
    r = np.linspace(0, source.a, n_r + 1)
    phi = np.linspace(0, 2 * np.pi, n_phi, endpoint=False)
    verts = [source.center.num.reshape(1, 3)]
    for rr in r[1:]:
        verts.append(_circle(source.center.num, source.frame, rr, phi))
    V = np.vstack(verts)
    tris, mids_r, mids_phi = [], [], []
    for j in range(n_phi):
        k = (j + 1) % n_phi
        tris.append((0, 1 + j, 1 + k))
        mids_r.append(r[1] / 2)
        mids_phi.append(phi[j] + np.pi / n_phi)
    for i in range(1, n_r):
        base0, base1 = 1 + (i - 1) * n_phi, 1 + i * n_phi
        for j in range(n_phi):
            k = (j + 1) % n_phi
            tris += [(base0 + j, base1 + j, base1 + k), (base0 + j, base1 + k, base0 + k)]
            rm = (r[i] + r[i + 1]) / 2
            mids_r += [rm, rm]
            mids_phi += [phi[j] + np.pi / n_phi] * 2
    T = np.array(tris)
    mr, mp = np.array(mids_r), np.array(mids_phi)
    _, coords = source._circle_coords(mp, radius=mr[:, None])
    coords["r"] = mr
    vals = source.density(**coords)
    return Mesh(V, T, vals, _density_scale(source, vals))


def _sphere_mesh(source: SphereSurface, n_theta: int = 12, n_phi: int = 24) -> Mesh:
    th = np.linspace(0, np.pi, n_theta + 1)
    phi = np.linspace(0, 2 * np.pi, n_phi, endpoint=False)
    TH, PH = np.meshgrid(th, phi, indexing="ij")
    V, _ = source._sphere_coords(TH.ravel(), PH.ravel())
    tris, mt, mp = [], [], []
    for i in range(n_theta):
        for j in range(n_phi):
            k = (j + 1) % n_phi
            a, b = i * n_phi + j, i * n_phi + k
            c, d = (i + 1) * n_phi + j, (i + 1) * n_phi + k
            tris += [(a, c, d), (a, d, b)]
            mt += [(th[i] + th[i + 1]) / 2] * 2
            mp += [phi[j] + np.pi / n_phi] * 2
    _, coords = source._sphere_coords(np.array(mt), np.array(mp))
    vals = source.density(**coords)
    return Mesh(V, np.array(tris), vals, _density_scale(source, vals))


def _line_pieces(source: InfiniteLine, region: Region) -> list[Polyline]:
    d = source.direction.num
    p0 = source.through.num
    span = clip_line(p0, d, region)
    if span is None:
        return []
    breaks, opacities = fade_breaks(*span, style.FADE_LENGTH * region.size, style.FADE_PIECES)
    value = source.density.value
    return [Polyline(np.vstack([p0 + t0 * d, p0 + t1 * d]), np.array([value, value]),
                     None, float(op))
            for t0, t1, op in zip(breaks[:-1], breaks[1:], opacities, strict=True)]


def _strip_mesh(source: Strip, region: Region, n_u: int = 12) -> Mesh | None:
    L = source.length_axis
    lo, hi = region.lo[L], region.hi[L]
    breaks, opacities = fade_breaks(lo, hi, style.FADE_LENGTH * region.size, style.FADE_PIECES)
    u = np.linspace(source.u1, source.u2, n_u + 1)
    um = (u[:-1] + u[1:]) / 2
    um_vals = source.density(**{source.width_name: um})
    verts, tris, vals, ops = [], [], [], []
    for t0, t1, op in zip(breaks[:-1], breaks[1:], opacities, strict=True):
        for i in range(n_u):
            quad = np.zeros((4, 3))
            quad[:, source.width_axis] = (u[i], u[i + 1], u[i + 1], u[i])
            quad[:, source.plane_axis] = source.plane
            quad[:, L] = (t0, t0, t1, t1)
            base = len(verts) * 4
            verts.append(quad)
            tris += [(base, base + 1, base + 2), (base, base + 2, base + 3)]
            vals += [um_vals[i]] * 2
            ops += [op] * 2
    vals = np.array(vals)
    return Mesh(np.vstack(verts), np.array(tris), vals, _density_scale(source, vals),
                opacities=np.array(ops))


# -- cross-sections -------------------------------------------------------------------------------
def _cut_polyline(p: Polyline, plane: Plane, tol: float, dot_radius: float):
    pts = p.points if not p.closed else np.vstack([p.points, p.points[:1]])
    vals = p.values if not p.closed else np.concatenate([p.values, p.values[:1]])
    d = plane.distance(pts)
    d = np.where(np.abs(d) <= tol, 0.0, d)
    if np.all(d == 0):
        return [replace(p, points=plane.project(p.points))]
    dots = []
    for i in range(len(pts) - 1):
        a, b = d[i], d[i + 1]
        if a == 0 and (i == 0 or d[i - 1] != 0):
            t = 0.0
        elif a * b < 0:
            t = a / (a - b)
        else:
            continue
        pos = plane.project((pts[i] + t * (pts[i + 1] - pts[i])).reshape(1, 3))[0]
        val = vals[i] + t * (vals[i + 1] - vals[i])
        dots.append(Dot(pos, dot_radius, float(val), p.scale, p.opacity))
    if d[-1] == 0 and len(d) > 1 and d[-2] != 0:
        dots.append(Dot(plane.project(pts[-1:])[0], dot_radius, float(vals[-1]), p.scale,
                        p.opacity))
    return dots


def _dedupe_dots(dots, tol):
    out = []
    for dot in dots:
        if all(np.linalg.norm(dot.position - o.position) > tol for o in out):
            out.append(dot)
    return out


def _cut_mesh(m: Mesh, plane: Plane, tol: float):
    d = plane.distance(m.vertices)
    d = np.where(np.abs(d) <= tol, 0.0, d)
    if np.all(d == 0):
        return [replace(m, vertices=plane.project(m.vertices))]
    segments, seg_vals, seg_ops = [], [], []
    ops = m.face_opacities()
    for t, tri in enumerate(m.triangles):
        pts = []
        for i in range(3):
            j = (i + 1) % 3
            a, b = d[tri[i]], d[tri[j]]
            if a == 0:
                pts.append(m.vertices[tri[i]])
            if a * b < 0:
                s = a / (a - b)
                pts.append(m.vertices[tri[i]] + s * (m.vertices[tri[j]] - m.vertices[tri[i]]))
        uniq = []
        for p in pts:
            if all(np.linalg.norm(p - q) > tol for q in uniq):
                uniq.append(p)
        if len(uniq) == 2:
            segments.append(plane.project(np.array(uniq)))
            seg_vals.append(m.values[t])
            seg_ops.append(ops[t])
    return _join_segments(segments, seg_vals, seg_ops, m.scale, tol)


def _join_segments(segments, values, opacities, scale, tol):
    """Greedy joining of segments that share endpoints into polylines."""
    key = lambda p: tuple(np.round(p / max(tol, 1e-15)).astype(np.int64))  # noqa: E731
    remaining = list(range(len(segments)))
    seen = set()
    lines = []
    while remaining:
        i = remaining.pop(0)
        sig = tuple(sorted((key(segments[i][0]), key(segments[i][1]))))
        if sig in seen:
            continue
        seen.add(sig)
        chain = [segments[i][0], segments[i][1]]
        vals = [values[i], values[i]]
        ops = [opacities[i]]
        grown = True
        while grown:
            grown = False
            for j in list(remaining):
                a, b = segments[j]
                sig_j = tuple(sorted((key(a), key(b))))
                if sig_j in seen:
                    remaining.remove(j)
                    continue
                if key(a) == key(chain[-1]):
                    chain.append(b)
                elif key(b) == key(chain[-1]):
                    chain.append(a)
                elif key(b) == key(chain[0]):
                    chain.insert(0, a)
                elif key(a) == key(chain[0]):
                    chain.insert(0, b)
                else:
                    continue
                vals.append(values[j])
                ops.append(opacities[j])
                seen.add(sig_j)
                remaining.remove(j)
                grown = True
        lines.append(Polyline(np.array(chain), np.array(vals[:len(chain)]), scale,
                              float(np.mean(ops))))
    return lines


def cut_shape(shape: BodyShape, plane: Plane, region: Region) -> BodyShape:
    """The body as the cross-section ``plane`` meets it: in full when it lies in the plane, its
    cut when it crosses it, else a faded projection (design D9)."""
    tol = 1e-9 * region.size
    dot_radius = 0.012 * region.size
    out: list = []
    for p in shape.primitives:
        if isinstance(p, Dot):
            if abs(plane.distance(p.position.reshape(1, 3))[0]) <= tol:
                out.append(replace(p, position=plane.project(p.position.reshape(1, 3))[0]))
        elif isinstance(p, Polyline):
            out += _cut_polyline(p, plane, tol, dot_radius)
        elif isinstance(p, Mesh):
            out += _cut_mesh(p, plane, tol)
        elif isinstance(p, SolidBall):
            h = abs(plane.distance(p.center.reshape(1, 3))[0])
            if h < p.radius:
                out.append(FilledDisc(plane.project(p.center.reshape(1, 3))[0],
                                      float(np.sqrt(p.radius**2 - h**2)), plane, p.value,
                                      p.scale))
    dots = _dedupe_dots([p for p in out if isinstance(p, Dot)], 1e-6 * region.size)
    out = [p for p in out if not isinstance(p, Dot)] + dots
    anchor = None if shape.label_anchor is None else plane.project(
        shape.label_anchor.reshape(1, 3))[0]
    if out:
        return BodyShape(shape.source, shape.name, out, anchor, shape.infinite, False)
    return project_shape(shape, plane)


def project_shape(shape: BodyShape, plane: Plane) -> BodyShape:
    """The body projected onto the plane, faded."""
    op = style.PROJECTION_OPACITY
    out: list = []
    for p in shape.primitives:
        if isinstance(p, Dot):
            out.append(replace(p, position=plane.project(p.position.reshape(1, 3))[0],
                               opacity=op))
        elif isinstance(p, Polyline):
            out.append(replace(p, points=plane.project(p.points), opacity=p.opacity * op))
        elif isinstance(p, Mesh):
            out.append(replace(p, vertices=plane.project(p.vertices), opacity=op))
        elif isinstance(p, SolidBall):
            out.append(FilledDisc(plane.project(p.center.reshape(1, 3))[0], p.radius, plane,
                                  p.value, p.scale, opacity=op))
    anchor = None if shape.label_anchor is None else plane.project(
        shape.label_anchor.reshape(1, 3))[0]
    return BodyShape(shape.source, shape.name, out, anchor, shape.infinite, True)
