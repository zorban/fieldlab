"""Views on a web page, without Manim (change fieldlab-online, design D4, D5).

The page calls :func:`connect` with a function that receives each view a program shows, as JSON.
While it is connected, ``System.view()`` needs no Manim, and ``view.show()`` and ``view.window()``
send the view to the page.

:func:`describe` turns a view into simple things to draw: lines, triangles, balls, discs and labels,
in scene units (the frame is 8 high, as in Manim), with their final colours. Everything that decides
what the picture looks like is here or in :mod:`.style`; the page only draws it. The Manim scene
(:mod:`.scene`) draws the same parts, and ``tests/viz/test_online_like_manim.py`` compares the two.
"""

from __future__ import annotations

import copy
import itertools
import json
import math
from collections.abc import Callable

import numpy as np

from fieldlab.errors import NotSupportedError
from fieldlab.viz import shapes as sh
from fieldlab.viz import style
from fieldlab.viz.labels import si_tex, to_tex
from fieldlab.viz.mapping import Mapper, on_a_body

VERSION = 1
GUIDE = "https://github.com/zorban/fieldlab/blob/main/docs/instalacija.md"

#: The order in which the parts of a flat picture cover each other; a layer is LAYER + its index.
AXES, BODIES, LAYER, POINTS = 0, 1, 2, 1000

_page: Callable[[str], None] | None = None


# -- the page -------------------------------------------------------------------------------------
def connect(show: Callable[[str], None] | None) -> None:
    """Send every shown view to ``show``, as JSON text; ``None`` ends the connection."""
    global _page
    _page = show


def connected() -> bool:
    return _page is not None


def send(view) -> None:
    _page(to_json(view))


def files_need_a_computer(what: str) -> NotSupportedError:
    """The error for pictures and videos in files, which only Manim can make."""
    return NotSupportedError(
        f"{what} makes files and videos with Manim, which needs FieldLab installed on a "
        f"computer; on this page use view.window(). How to install FieldLab: {GUIDE}"
    )


def to_json(view) -> str:
    return json.dumps(describe(view), ensure_ascii=False, allow_nan=False,
                      separators=(",", ":"))


# -- the description ------------------------------------------------------------------------------
def describe(view) -> dict:
    """The finished picture of ``view`` as plain lists, numbers and strings.

    It always has the axes, legend, names and title; ``shown`` says which of them the view has on,
    so the page can turn them off and on without asking Python."""
    full = copy.copy(view)
    full._show_axes = full._show_legend = full._show_labels = full._show_title = True
    return _Description(full.compute()).result(
        {"axes": view.axes, "legend": view.legend, "names": view.labels, "title": view.show_title})


def _round(values) -> list:
    return np.round(np.asarray(values, dtype=float), 4).ravel().tolist()


class _Description:
    def __init__(self, computed):
        self.c, self.p, self.k = computed, computed.palette, computed.text_scale
        self.map = Mapper(computed)
        self.three_d = computed.plane is None
        self.items: list[dict] = []
        self.labels: list[dict] = []

    def result(self, shown: dict) -> dict:
        c = self.c
        self.axes()
        for shape in c.bodies:
            self.body(shape)
        looks = c.layer_styles or [None] * len(c.layers)
        for i, (layer, look) in enumerate(zip(c.layers, looks, strict=True)):
            w, o = (1.0, 1.0) if look is None else (look.width, look.opacity)
            getattr(self, layer.kind)(layer, w, o, LAYER + i)
        return {
            "version": VERSION, "mode": "3d" if self.three_d else "plane",
            "camera": [float(a) for a in c.camera],
            "textScale": self.k,
            "background": self.p.background, "color": self.p.text, "shown": shown,
            "title": {"parts": self._parts(c.title), "size": self._em(style.TITLE_SIZE,
                                                                      style.TEXT_EM)},
            "legend": {"rows": [self._legend_row(entry) for entry in c.legend],
                       "size": self._em(style.LEGEND_SIZE, style.TEXT_EM)},
            "items": self.items, "labels": self.labels,
        }

    # -- things to draw ---------------------------------------------------------------------------
    def _add(self, kind: str, part: str, order: int, opacity: float, **data) -> None:
        self.items.append({"type": kind, "part": part, "order": order,
                           "opacity": round(float(opacity), 4), **data})

    def _lines(self, paths, color, width, opacity, part, order, colors=None) -> None:
        """Lines through scene points; ``colors`` gives each path its own."""
        paths = [_round(p) for p in paths if len(p) > 1]
        if paths:
            data = {"paths": paths, "width": round(float(width), 3), "color": color}
            if colors is not None:
                data["colors"] = colors
            self._add("lines", part, order, opacity, **data)

    def _triangles(self, corners, color, opacity, part, order, **data) -> None:
        if len(corners):
            self._add("triangles", part, order, opacity, points=_round(corners), color=color,
                      **data)

    def _head(self, tip, d, length, width) -> list:
        """The corners of an arrowhead with its tip at ``tip`` along the unit vector ``d``; in 3D
        two of them crossed (crossed-arrowheads D1)."""
        if not self.three_d:
            sides = [np.array([-d[1], d[0], 0.0])]
        else:
            ref = np.array([0.0, 0.0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
            w = np.cross(d, ref)
            w /= np.linalg.norm(w)
            sides = [w, np.cross(d, w)]
        back = tip - d * length
        return [p for w in sides for p in (tip, back + w * width / 2, back - w * width / 2)]

    def _arrow(self, start, end, tip):
        """(shaft, head corners) of an arrow between scene points; its head is ``tip`` long, at
        most half the arrow."""
        length = float(np.linalg.norm(end - start))
        if length == 0:
            return None
        d, tip = (end - start) / length, min(tip, length / 2)
        return [start, end - d * tip], self._head(end, d, tip, tip)

    def _small_head(self, at, direction, length) -> list:
        """The narrower arrowhead centred on a field line, or on the end of a component."""
        p = self.map.one(at)
        d = self.map.one(np.asarray(at) + direction) - p
        n = np.linalg.norm(d)
        if n == 0:
            return []
        d /= n
        return self._head(p + d * length / 2, d, length, length * 2 / 3)

    # -- texts ------------------------------------------------------------------------------------
    def _em(self, size, em=style.TEX_EM) -> float:
        return round(size * em * self.k, 4)

    @staticmethod
    def _parts(parts) -> list:
        return [list(part) for part in parts or []]

    def _label(self, role, tex, at, size, color, opacity=1.0, part="layers", **data) -> None:
        self.labels.append({"role": role, "part": part, "tex": tex, "at": _round(at),
                            "size": self._em(size), "color": color,
                            "opacity": round(float(opacity), 4), **data})

    def _legend_row(self, entry) -> dict:
        ramp = self.p.magnitude_ramp        # strong to weak, as the Manim legend shows it
        colors = {"vectors": [ramp[-1], ramp[0]], "lines": [self.p.lines],
                  "equipotentials": [self.p.equipotentials], "force": [self.p.force],
                  "point": [self.p.point]}[entry.kind]
        return {"parts": self._parts(entry.parts), "kind": entry.kind, "colors": colors,
                "width": entry.style.width, "opacity": entry.style.opacity}

    # -- parts ------------------------------------------------------------------------------------
    def axes(self) -> None:
        c, gray = self.c, self.p.axes
        origin = np.clip(np.zeros(3), c.region.lo, c.region.hi)
        lines, heads = [], []
        for axis in c.axes:
            a, b = origin.copy(), origin.copy()
            a[axis.index], b[axis.index] = axis.lo, axis.hi
            start, end = self.map.one(a), self.map.one(b)
            length = np.linalg.norm(end - start)
            shaft, head = self._arrow(start, end, min(style.ARROW_TIP_LENGTH,
                                                      style.AXIS_TIP_RATIO * length))
            lines.append(shaft)
            heads += head
            off = np.zeros(3)
            off[1 if axis is c.axes[0] else 0] = -style.TICK_HALF_LENGTH
            for t, text in zip(axis.ticks, axis.tick_labels, strict=True):
                p = origin.copy()
                p[axis.index] = t
                q = self.map.one(p)
                lines.append([q - off, q + off])
                if (t == 0 and axis is not c.axes[0]) or on_a_body(c.bodies, self.map, q):
                    continue    # "0" once at the origin; nothing hidden under a charge
                self._label("tick", text, q + (1 + style.TICK_LABEL_GAP * self.k) * off,
                            style.TICK_SIZE, gray, part="axes")
            self._label("axis", axis.label_tex,
                        end + style.AXIS_LABEL_GAP * self.k * (end - start) / length,
                        style.AXIS_LABEL_SIZE, gray, part="axes")
        self._lines(lines, gray, style.AXIS_WIDTH, 1.0, "axes", AXES)
        self._triangles(heads, gray, 1.0, "axes", AXES)

    def body(self, shape) -> None:
        # a source drawn as dots only is drawn above the layers (sizes-and-opacity design D2)
        dots = bool(shape.primitives) and all(isinstance(p, sh.Dot) for p in shape.primitives)
        order = POINTS if dots else BODIES
        extent = []
        for p in shape.primitives:
            def opacity(value):
                return style.PROJECTION_OPACITY if shape.faded else value

            if isinstance(p, sh.Dot | sh.SolidBall | sh.FilledDisc):
                center = self.map.one(p.position if isinstance(p, sh.Dot) else p.center)
                radius = self.map.length(p.radius)
                flat = (not self.three_d or isinstance(p, sh.FilledDisc)
                        or (isinstance(p, sh.Dot) and shape.faded))
                color = self.p.charge_color(p.value, p.scale)
                self._add("disc" if flat else "ball", "bodies", order, opacity(p.opacity),
                          center=_round(center), radius=round(float(radius), 4), color=color)
                extent += [center - radius, center + radius]
            elif isinstance(p, sh.Polyline):
                pts = np.vstack([p.points, p.points[:1]]) if p.closed else p.points
                vals = np.concatenate([p.values, p.values[:1]]) if p.closed else p.values
                pts = self.map(pts)
                if p.scale is None:
                    paths, colors = [pts], None
                else:
                    paths = [pts[i:i + 2] for i in range(len(pts) - 1)]
                    colors = [self.p.charge_color((a + b) / 2, p.scale)
                              for a, b in itertools.pairwise(vals)]
                self._lines(paths, self.p.charge_color(vals[0]), style.BODY_WIDTH,
                            opacity(p.opacity), "bodies", order, colors)
                extent += [pts.min(axis=0), pts.max(axis=0)]
            elif isinstance(p, sh.Mesh):
                V = self.map(p.vertices)
                faces = [opacity(style.MESH_OPACITY * o) for o in p.face_opacities()]
                self._triangles(V[p.triangles].reshape(-1, 3), None, 1.0, "bodies", order,
                                colors=[self.p.charge_color(v, p.scale) for v in p.values],
                                opacities=[round(float(o), 4) for o in faces])
                extent += [V.min(axis=0), V.max(axis=0)]
        if shape.label_anchor is not None:
            away = {}
            if extent:
                away["from"] = _round((np.min(extent, axis=0) + np.max(extent, axis=0)) / 2)
            self._label("name", to_tex(shape.name), self.map.one(shape.label_anchor),
                        style.NAME_SIZE, self.p.text,
                        style.PROJECTION_OPACITY if shape.faded else 1.0, part="names", **away)

    # -- layers, by their kind --------------------------------------------------------------------
    def vectors(self, layer, w, o, order) -> None:
        by_color: dict[str, tuple[list, list]] = {}
        for p, d, length, t in zip(layer.starts, layer.directions, layer.lengths, layer.t,
                                   strict=True):
            head = length if layer.tip_length is None else min(length, layer.tip_length)
            arrow = self._arrow(self.map.one(p), self.map.one(p + d * length),
                                style.VECTOR_TIP_RATIO * self.map.length(head) * w)
            if arrow is not None:
                shafts, heads = by_color.setdefault(self.p.magnitude_color(t), ([], []))
                shafts.append(arrow[0])
                heads += arrow[1]
        for color, (shafts, heads) in by_color.items():
            self._lines(shafts, color, style.WIDTHS["vectors"] * w, o, "layers", order)
            self._triangles(heads, color, o, "layers", order)

    def lines(self, layer, w, o, order) -> None:
        self._lines([self.map(line) for line in layer.lines], self.p.lines,
                    style.WIDTHS["lines"] * w, o, "layers", order)
        region = self.c.region
        size = style.LINE_ARROW * region.size * region.scale * w
        heads = [c for pos, d in layer.arrows
                 for c in self._small_head(pos, d * 1e-3 * region.size, size)]
        self._triangles(heads, self.p.lines, o, "layers", order)

    def equipotentials(self, layer, w, o, order) -> None:
        color = self.p.equipotentials
        self._lines([self.map(pts) for _, pts in layer.lines], color,
                    style.WIDTHS["equipotentials"] * w, o, "layers", order)
        for (pos, text), level in zip(layer.labels, layer.label_levels, strict=True):
            self._label("value", si_tex(text), self.map.one(pos), style.VALUE_SIZE, color, o,
                        level=abs(float(level)))

    def forces(self, layer, w, o, order) -> None:
        color, region = self.p.force, self.c.region
        for arrow in layer.arrows:
            start = self.map.one(arrow.start)
            if arrow.zero:
                up = np.array([0, style.ZERO_FORCE_LABEL * region.size, 0])
                self._label("force", "F = 0", self.map.one(arrow.start + up), style.NAME_SIZE,
                            color, o, **{"from": _round(start)})
                continue
            drawn = self._arrow(start, self.map.one(arrow.start + arrow.vector),
                                style.FORCE_TIP * w)
            if drawn is not None:
                self._lines([drawn[0]], color, style.WIDTHS["forces"] * w, o, "layers", order)
                self._triangles(drawn[1], color, o, "layers", order)
            for _, component in arrow.components:
                end = self.map.one(arrow.start + component)
                self._lines(_dashes(start, end), color, style.WIDTHS["components"] * w, o,
                            "layers", order)
                self._triangles(self._small_head(arrow.start + component, component,
                                                 style.COMPONENT_TIP * w),
                                color, o, "layers", order)
            tip = arrow.start + arrow.vector * style.FORCE_LABEL_REACH
            if w > 1:   # beside a thick arrow's wider tip
                extra = (w - 1) * style.FORCE_TIP / 2 / region.scale
                tip = tip + arrow.vector / np.linalg.norm(arrow.vector) * extra
            self._label("force", rf"\vec F_{{{arrow.name_tex}}}", self.map.one(tip),
                        style.NAME_SIZE, color, o, **{"from": _round(start)})

    def point(self, layer, w, o, order) -> None:
        opacity = o * (style.PROJECTION_OPACITY if layer.faded else 1.0)
        P = np.asarray(layer.position, dtype=float)
        at = self.map.one(P)
        self._add("disc" if not self.three_d else "ball", "layers", order, opacity,
                  center=_round(at), radius=style.POINT_DOT_RADIUS, color=self.p.point, flat=True)
        # beside the dot, on the first side clear of the arrows that start at the point: the page
        # knows the label's size, so it chooses
        i, j = (0, 1) if self.c.plane is None else self.c.plane.in_plane
        places = []
        for si, sj in style.POINT_LABEL_SIGNS:
            off = np.zeros(3)
            off[[i, j]] = np.array([si, sj]) * style.POINT_LABEL_OFFSET * self.c.region.size
            places.append(_round(self.map.one(P + off)))
        self._label("point", layer.name_tex, places[0], style.NAME_SIZE, self.p.text, opacity,
                    places=places, arrows=self._arrows_at(P), **{"from": _round(at)})

    def _arrows_at(self, P) -> list:
        """The field vectors that start at ``P``, as pairs of scene points."""
        return [[_round(self.map.one(start)), _round(self.map.one(start + d * length))]
                for layer in self.c.layers if layer.kind == "vectors"
                for start, d, length in zip(layer.starts, layer.directions, layer.lengths,
                                            strict=True)
                if np.linalg.norm(start - P) <= 1e-9 * self.c.region.size]


def _dashes(start, end, dash=0.05) -> list:
    """A dashed line as Manim's ``DashedLine`` divides it: half dashes, half gaps."""
    length = float(np.linalg.norm(end - start))
    n = max(2, math.ceil(length / dash / 2))
    on, off = 0.5 / n, 0.5 / (n - 1)
    return [[start + (end - start) * t, start + (end - start) * (t + on)]
            for t in (i * (on + off) for i in range(n))]
