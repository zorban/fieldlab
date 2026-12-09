"""Turns a computed view into a Manim scene (design D10, D11, D13). This is the only module that
builds Mobjects.

3D views are a ``ThreeDScene``; cross-sections a plain 2D ``Scene``. Bodies are the only 3D
surfaces (low resolution); arrows, field lines, contours and tubes are flat VMobjects placed in
space, which the Cairo renderer draws 10–100× faster than ``Arrow3D``/``Line3D``.
Words are Pango text in the view's alphabet; names and formulas are LaTeX (always Latin).

The same builder serves both of Manim's renderers: Cairo for ``show()``, ``render()`` and
``scene_class()``, OpenGL for the interactive ``window()``. Where they differ (plain VMobjects,
labels that face the camera, overlays fixed on the screen) the builder asks which one is active.
"""

from __future__ import annotations

import html

import numpy as np

from fieldlab.viz import require_manim, style
from fieldlab.viz import shapes as sh
from fieldlab.viz.labels import si_tex
from fieldlab.viz.style import (
    AXIS_LABEL_SIZE,
    LEGEND_SIZE,
    NAME_SIZE,
    TICK_SIZE,
    TITLE_SIZE,
    VALUE_SIZE,
    WIDTHS,
)

ORBIT_SECONDS = 8.0
#: Anti-aliasing margin for text under OpenGL (pixels). OpenGL widens every filled shape by
#: Manim's 1.5, which makes small glyphs look bold; 0.25 is close to Cairo's letter weight, and 0
#: loses thin strokes such as minus signs.
OPENGL_TEXT_ANTI_ALIAS = 0.25
#: OpenGL's camera angle θ is measured from a different axis than Cairo's (degrees to add).
OPENGL_THETA_OFFSET = 90.0
LAYER_SECONDS = 1.2
#: Manim's default arrow tip length, which also caps a tip (a thick layer needs longer ones).
ARROW_TIP_LENGTH = 0.35
#: Legend rows wider than this (scene units, at the medium text size) are wrapped onto more
#: lines; with a larger text size it grows, up to LEGEND_MAX_FRAME of the frame's width.
LEGEND_MAX_WIDTH = 3.0
LEGEND_MAX_FRAME = 0.4
#: Distance of the title and the legend from the frame's edges.
OVERLAY_EDGE = 0.3
#: Cairo ThreeDCamera's focal distance (its default), for the screen box of a 3D plot.
FOCAL_DISTANCE = 20.0
#: At most this many scale-and-shift steps when fitting the plot (labels keep their size).
FIT_STEPS = 12
#: Free space kept at the frame edges and between the plot, the title and the legend.
MARGIN = 0.25
#: Names (sources, points, forces) are drawn above everything else (Cairo sorts by z_index).
NAME_Z_INDEX = 10
#: Point charges are drawn above the layers' lines and arrows, under the names (design D2).
POINT_Z_INDEX = 5
#: In 3D, tick values closer than this (scene units) to a name label are left out.
TICK_CLEARANCE_3D = 0.5


def rich_text(parts, font_size: float = LEGEND_SIZE, color: str = style.SCREEN.text):
    """A row of Pango text (words, any alphabet) and MathTex (symbols) on one baseline."""
    m = require_manim()
    from fieldlab.viz.tex import serbian_tex_template

    # Each piece is typeset with a trailing marker "x"; the marker's bottom is the piece's
    # baseline (descenders and subscripts go below it). The marker is then removed.
    pieces = []      # (mobject, baseline offset from its own centre)
    for kind, content in parts:
        if kind == "text":
            content = content.strip()
            if not content:
                continue
            markup = f'<span lang="sr">{html.escape(content, quote=False)}x</span>'
            mob = m.MarkupText(markup, font=style.TEXT_FONT, font_size=font_size, color=color)
        else:
            mob = m.MathTex(content, r"\mathrm{x}", tex_template=serbian_tex_template(),
                            font_size=font_size * 1.15, color=color)
        marker = mob[-1]
        baseline = marker.get_bottom()[1]
        mob.remove(marker)
        pieces.append((mob, baseline - mob.get_center()[1]))
    group = m.VGroup(*(p for p, _ in pieces))
    if not pieces:
        return group
    group.arrange(m.RIGHT, buff=0.12 * font_size / LEGEND_SIZE)
    base = pieces[0][0].get_center()[1] + pieces[0][1]
    for mob, offset in pieces:
        mob.shift(m.UP * (base - (mob.get_center()[1] + offset)))
    return group


def _outlined(m, mob, background: str):
    """An outline in the background colour behind a label, so it stays readable over lines and
    arrows (Cairo only: under OpenGL a stroke behind the fill is drawn over it and hides the
    letters)."""
    if not _uses_opengl(m):
        mob.set_stroke(background, width=4, background=True)
    return mob


class _Mapper:
    """Metres → scene coordinates (3D, or the plane's two axes for a cross-section)."""

    def __init__(self, computed):
        self.region = computed.region
        self.plane = computed.plane

    def __call__(self, P):
        P = np.atleast_2d(np.asarray(P, dtype=float))
        Q = self.region.to_scene(P)
        if self.plane is None:
            return Q
        i, j = self.plane.in_plane
        out = np.zeros_like(Q)
        out[:, 0], out[:, 1] = Q[:, i], Q[:, j]
        return out

    def one(self, p):
        return self(p)[0]

    def length(self, metres):
        return metres * self.region.scale


def build_scene_class(view):
    """The Manim scene class for ``view`` (its geometry is computed when it is rendered)."""
    m = require_manim()
    three_d = view.plane is None
    base = m.ThreeDScene if three_d else m.Scene

    class FieldLabScene(base):
        animate_layers = True

        if three_d:
            def __init__(self, *args, **kwargs):
                kwargs.setdefault("camera_class", _layered_three_d_camera(m))
                super().__init__(*args, **kwargs)

        def construct(self):
            computed = view.compute()
            self.fieldlab_view = computed
            builder = _Builder(m, computed, self, three_d)
            self.fieldlab_builder = builder     # for tests: its screen projection
            builder.build(animate=type(self).animate_layers)

    FieldLabScene.__name__ = "FieldLabScene"
    return FieldLabScene


def _layered_three_d_camera(m):
    """Cairo's 3D camera, keeping ``z_index`` order after its depth sort (design D2).

    ``ThreeDCamera`` draws the shaded faces of every sphere before all flat mobjects, whatever
    their ``z_index``. Sorting its result again by ``z_index`` (a stable sort) lifts point charges
    above the layers and names above everything, and keeps the faces' depth order within a level.
    """
    class _LayeredThreeDCamera(m.ThreeDCamera):
        def get_mobjects_to_display(self, *args, **kwargs):
            mobjects = super().get_mobjects_to_display(*args, **kwargs)
            return sorted(mobjects, key=lambda mob: mob.z_index)

    return _LayeredThreeDCamera


def _uses_opengl(m) -> bool:
    from manim.constants import RendererType

    return m.config.renderer == RendererType.OPENGL


def _thin_text_anti_alias(renderer) -> None:
    """Draw mobjects marked ``fieldlab_text`` with a thinner anti-aliasing margin (OpenGL).

    The margin is a renderer-wide uniform applied after each mobject's own, so this wraps the
    renderer's ``render_mobject`` (this renderer instance only) and swaps it per mobject.
    """
    if getattr(renderer, "fieldlab_thin_text", False):
        return
    original = renderer.render_mobject

    def render_mobject(mobject):
        if not getattr(mobject, "fieldlab_text", False):
            return original(mobject)
        uniforms = renderer.perspective_uniforms
        normal = uniforms.get("anti_alias_width")
        if normal is not None:
            uniforms["anti_alias_width"] = normal * OPENGL_TEXT_ANTI_ALIAS / 1.5
        try:
            return original(mobject)
        finally:
            if normal is not None:
                uniforms["anti_alias_width"] = normal

    renderer.render_mobject = render_mobject
    renderer.fieldlab_thin_text = True


class _Builder:
    def __init__(self, m, computed, scene, three_d):
        self.m, self.c, self.scene, self.three_d = m, computed, scene, three_d
        self.map = _Mapper(computed)
        self.opengl = _uses_opengl(m)
        #: the view's text size factor (1 = medium, design D6)
        self.k = computed.text_scale
        #: the view's colours (svg-and-print-theme design D2)
        self.p = computed.palette

    # -- helpers ----------------------------------------------------------------------------------
    def _label(self, tex, at, size=None, color=None, opacity=1.0, away_from=None):
        """A LaTeX label centred at ``at``; ``size`` (default: the name size) is scaled by the
        view's text size. A label larger than medium moves away from ``away_from`` (a scene
        point: its body or arrow) by the growth of its half diagonal, so it stays beside it."""
        from fieldlab.viz.tex import serbian_tex_template

        size = (NAME_SIZE if size is None else size) * self.k
        mob = self.m.MathTex(tex, tex_template=serbian_tex_template(), font_size=size,
                             color=self.p.text if color is None else color)
        center = self.map.one(at)
        if self.k > 1 and away_from is not None:
            direction = center - np.asarray(away_from, dtype=float)
            norm = np.linalg.norm(direction)
            if norm > 0:
                half_diagonal = np.hypot(mob.width, mob.height) / 2 / self.k
                center = center + direction / norm * (self.k - 1) * half_diagonal
        mob.move_to(center)
        if away_from is not None:
            # what the label belongs to: when the plot is made smaller the label keeps its
            # offset from this point (_fit_inside)
            mob.fieldlab_anchor = np.array(away_from, dtype=float)
        mob.set_opacity(opacity)
        return _outlined(self.m, mob, self.p.background)

    def _vmobject(self, **kwargs):
        """A plain VMobject of the active renderer (Manim's VMobject is Cairo-only)."""
        if self.opengl:
            from manim.mobject.opengl.opengl_vectorized_mobject import OpenGLVMobject

            return OpenGLVMobject(**kwargs)
        return self.m.VMobject(**kwargs)

    def _fix_orientation(self, *mobs):
        """Labels that keep facing the camera (3D). Under Cairo the camera keeps a list of them
        (they are added to the scene again later); under OpenGL each mobject carries the flag."""
        if not (self.three_d and mobs):
            return
        if self.opengl:
            for mob in mobs:
                mob.fix_orientation()
                mob.depth_test = False      # drawn over the scene, as Cairo does
        else:
            self.scene.add_fixed_orientation_mobjects(*mobs)
            self.scene.remove(*mobs)

    def _fix_in_frame(self, *mobs):
        """The title and legend: fixed on the screen while the camera turns, moves or zooms."""
        if not mobs:
            return
        if self.opengl:
            for mob in mobs:
                mob.fix_in_frame()
        elif self.three_d:
            self.scene.add_fixed_in_frame_mobjects(*mobs)
            self.scene.remove(*mobs)

    def _polyline(self, points, color, width, opacity=1.0):
        mob = self._vmobject(stroke_color=color, stroke_width=width, stroke_opacity=opacity)
        mob.set_points_as_corners(self.map(points))
        return mob

    def _triangle(self, at, direction, length, color, opacity=1.0):
        """A flat arrowhead with its tip along ``direction`` (scene units)."""
        p = self.map.one(at)
        d = self.map.one(np.asarray(at) + direction) - p
        n = np.linalg.norm(d)
        if n == 0:
            return None
        d /= n
        ref = np.array([0.0, 0.0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0])
        w = np.cross(d, ref)
        w /= np.linalg.norm(w)
        tip, back = p + d * length / 2, p - d * length / 2
        tri = self.m.Polygon(tip, back + w * length / 3, back - w * length / 3,
                             stroke_width=0, fill_color=color, fill_opacity=opacity)
        if not self.three_d:
            return tri
        return self._crossed(self.m.VGroup(tri), tri, d, p)

    def _crossed(self, mob, head, direction, about):
        """In 3D, add to ``mob`` a copy of the flat ``head`` turned 90° about ``direction``
        through ``about``: from any camera angle one of the two is seen at least about 70% as
        wide as face-on (crossed-arrowheads D1). A cross-section keeps one triangle."""
        if self.three_d:
            mob.add(head.copy().rotate(np.pi / 2, axis=direction, about_point=about))
        return mob

    def _arrow(self, start, vector, color, width, opacity=1.0, tip=0.18):
        """An arrow with a tip ``tip`` long (scene units), at most half the arrow's length."""
        s, e = self.map.one(start), self.map.one(np.asarray(start) + vector)
        length = np.linalg.norm(e - s)
        if length == 0:
            return None
        # Manim also caps a tip at its default length (0.35); a thick layer may need more
        arrow = self.m.Arrow(s, e, buff=0, stroke_width=width, color=color,
                             tip_length=max(ARROW_TIP_LENGTH, tip),
                             max_tip_length_to_length_ratio=min(0.5, tip / length),
                             max_stroke_width_to_length_ratio=1e3)
        return self._crossed(arrow, arrow.get_tip(), e - s, e).set_opacity(opacity)

    # -- parts ------------------------------------------------------------------------------------
    def axes(self):
        m, c = self.m, self.c
        group, labels, ticks = m.VGroup(), [], []
        origin = np.clip(np.zeros(3), c.region.lo, c.region.hi)
        tick = 0.06
        for axis in c.axes:
            a = origin.copy()
            b = origin.copy()
            a[axis.index], b[axis.index] = axis.lo, axis.hi
            start, end = self.map.one(a), self.map.one(b)
            arrow = m.Arrow(start, end, buff=0, stroke_width=2, color=self.p.axes,
                            max_tip_length_to_length_ratio=0.03)
            group.add(self._crossed(arrow, arrow.get_tip(), end - start, end))
            for t, text in zip(axis.ticks, axis.tick_labels, strict=True):
                p = origin.copy()
                p[axis.index] = t
                q = self.map.one(p)
                label_it = not self._on_a_body(q) and not (t == 0 and axis is not c.axes[0])
                other = 1 if (self.three_d and axis.index == 0) or (
                    not self.three_d and axis is c.axes[0]) else 0
                off = np.zeros(3)
                off[other] = -tick
                group.add(m.Line(q - off, q + off, stroke_width=2, color=self.p.axes))
                if not label_it:
                    continue    # "0" once at the origin; nothing hidden under a charge
                lab = _outlined(m, m.MathTex(text, font_size=TICK_SIZE * self.k,
                                             color=self.p.axes), self.p.background)
                lab.move_to(q + (1 + 2.5 * self.k) * off)
                ticks.append(lab)
            end = self.map.one(b)
            direction = end - self.map.one(a)
            direction /= np.linalg.norm(direction)
            lab = m.MathTex(axis.label_tex, font_size=AXIS_LABEL_SIZE * self.k,
                            color=self.p.axes)
            lab.move_to(end + 0.45 * self.k * direction)
            labels.append(lab)
        return group, labels, ticks

    def _on_a_body(self, q, clearance=0.25):
        """Whether scene point ``q`` lies on (or right next to) a compact body."""
        for shape in self.c.bodies:
            for p in shape.primitives:
                if isinstance(p, sh.Dot):
                    center, radius = p.position, p.radius
                elif isinstance(p, sh.SolidBall | sh.FilledDisc):
                    center, radius = p.center, p.radius
                else:
                    continue
                if np.linalg.norm(self.map.one(center) - q) < self.map.length(radius) + clearance:
                    return True
        return False

    def body(self, shape):
        m = self.m
        group = m.VGroup()
        faded = style.PROJECTION_OPACITY if shape.faded else 1.0
        for p in shape.primitives:
            if isinstance(p, sh.Dot):
                color = self.p.charge_color(p.value, p.scale)
                r = self.map.length(p.radius)
                if self.three_d and not shape.faded:      # a ball, from every side
                    mob = m.Sphere(self.map.one(p.position), radius=r, resolution=(10, 20))
                    mob.set_fill(color, opacity=p.opacity).set_stroke(width=0)
                    mob.set_color(color)
                else:
                    mob = m.Dot(self.map.one(p.position), radius=r, color=color)
                    mob.set_opacity(p.opacity)
                group.add(mob)
            elif isinstance(p, sh.Polyline):
                pts = np.vstack([p.points, p.points[:1]]) if p.closed else p.points
                vals = np.concatenate([p.values, p.values[:1]]) if p.closed else p.values
                if p.scale is None:
                    group.add(self._polyline(pts, self.p.charge_color(vals[0]), 7, p.opacity))
                else:
                    for k in range(len(pts) - 1):
                        color = self.p.charge_color((vals[k] + vals[k + 1]) / 2, p.scale)
                        group.add(self._polyline(pts[k:k + 2], color, 7, p.opacity))
            elif isinstance(p, sh.Mesh):
                V = self.map(p.vertices)
                ops = p.face_opacities()
                for tri, value, op in zip(p.triangles, p.values, ops, strict=True):
                    face = m.ThreeDVMobject() if self.three_d else self._vmobject()
                    face.set_points_as_corners([V[tri[0]], V[tri[1]], V[tri[2]], V[tri[0]]])
                    face.set_fill(self.p.charge_color(value, p.scale), opacity=0.8 * op)
                    face.set_stroke(width=0)
                    group.add(face)
            elif isinstance(p, sh.SolidBall):
                color = self.p.charge_color(p.value, p.scale)
                mob = m.Sphere(self.map.one(p.center), radius=self.map.length(p.radius),
                               resolution=(16, 24))
                mob.set_fill(color, opacity=p.opacity).set_stroke(width=0)
                group.add(mob)
            elif isinstance(p, sh.FilledDisc):
                color = self.p.charge_color(p.value, p.scale)
                group.add(m.Circle(radius=self.map.length(p.radius), color=color,
                                   fill_color=color, fill_opacity=p.opacity,
                                   stroke_opacity=p.opacity)
                          .move_to(self.map.one(p.center)))
        if shape.faded:
            group.set_opacity(faded)
        # a source drawn as dots only (a point charge, or a line seen end-on) is drawn above the
        # layers, so a force arrow from its centre does not hide its sign (design D2)
        group.fieldlab_point = bool(shape.primitives) and all(
            isinstance(p, sh.Dot) for p in shape.primitives)
        label = None
        if self.c.labels and shape.label_anchor is not None:
            from fieldlab.viz.labels import to_tex

            label = self._label(to_tex(shape.name), shape.label_anchor, opacity=faded,
                                away_from=group.get_center() if len(group) else None)
        return group, label

    def layer(self, layer, look=None):
        """One layer's group and labels, drawn with its style ``look`` (width factor ``w`` and
        opacity ``o``, design D6)."""
        m = self.m
        w, o = (1.0, 1.0) if look is None else (look.width, look.opacity)
        group, labels = m.VGroup(), []
        if layer.kind == "vectors":
            for p, d, length, t in zip(layer.starts, layer.directions, layer.lengths, layer.t,
                                       strict=True):
                # arrows at given points keep the heads of shorter arrows (tip_length)
                head = length if layer.tip_length is None else min(length, layer.tip_length)
                a = self._arrow(p, d * length, self.p.magnitude_color(t), WIDTHS["vectors"] * w,
                                o, tip=0.35 * self.map.length(head) * w)
                if a is not None:
                    group.add(a)
        elif layer.kind == "lines":
            for line in layer.lines:
                group.add(self._polyline(line, self.p.lines, WIDTHS["lines"] * w, o))
            size = 0.025 * self.c.region.size * self.c.region.scale * w
            for pos, d in layer.arrows:
                tri = self._triangle(pos, d * 1e-3 * self.c.region.size, size, self.p.lines,
                                     o)
                if tri is not None:
                    group.add(tri)
        elif layer.kind == "equipotentials":
            for _, pts in layer.lines:
                group.add(self._polyline(pts, self.p.equipotentials,
                                         WIDTHS["equipotentials"] * w, o))
            for (pos, text), level in zip(layer.labels, layer.label_levels, strict=True):
                value = self._label(si_tex(text), pos, size=VALUE_SIZE,
                                    color=self.p.equipotentials, opacity=o)
                value.fieldlab_level = level
                labels.append(value)
        elif layer.kind == "forces":
            for arrow in layer.arrows:
                if arrow.zero:
                    labels.append(self._label("F = 0", arrow.start + np.array(
                        [0, 0.06 * self.c.region.size, 0]), color=self.p.force,
                        opacity=o, away_from=self.map.one(arrow.start)))
                    continue
                a = self._arrow(arrow.start, arrow.vector, self.p.force,
                                WIDTHS["forces"] * w, o, tip=0.3 * w)
                if a is not None:
                    group.add(a)
                for _, comp in arrow.components:
                    s = self.map.one(arrow.start)
                    e = self.map.one(arrow.start + comp)
                    # stroke only: set_opacity would also fill the dashes
                    group.add(m.DashedLine(s, e, stroke_width=WIDTHS["components"] * w,
                                           color=self.p.force).set_stroke(opacity=o))
                    tri = self._triangle(arrow.start + comp, comp,
                                         0.18 * w, self.p.force, o)
                    if tri is not None:
                        group.add(tri)
                tip = arrow.start + arrow.vector * 1.12
                if w > 1:
                    # a thick arrow's wider tip: the label moves out by the extra half width
                    extra = (w - 1) * 0.3 / 2 / self.c.region.scale
                    tip = tip + arrow.vector / np.linalg.norm(arrow.vector) * extra
                labels.append(self._label(rf"\vec F_{{{arrow.name_tex}}}", tip,
                                          color=self.p.force, opacity=o,
                                          away_from=self.map.one(arrow.start)))
        elif layer.kind == "point":
            # the layer's opacity times the projection fade of a point outside the plane
            opacity = o * (style.PROJECTION_OPACITY if layer.faded else 1.0)
            group.add(m.Dot(self.map.one(layer.position), radius=0.05,
                            color=self.p.point).set_opacity(opacity))
            labels.append(self._point_label(layer, opacity))
        return group, labels

    #: label offsets around a marked point, in the order tried (today's first), as signs along
    #: the two axes of the picture's plane (x and y in 3D)
    POINT_LABEL_SIGNS = ((1, 1), (-1, 1), (1, -1), (-1, -1))

    def _point_label(self, layer, opacity):
        """A point's label beside its dot; when a field-vector arrow starts at the point, on the
        side of the dot away from the arrow as the picture shows it (longer-point-arrows D3)."""
        P = np.asarray(layer.position, dtype=float)
        i, j = (0, 1) if self.c.plane is None else self.c.plane.in_plane
        anchor = self.map.one(P)
        arrows = self._arrows_at(P)
        best, best_distance = None, -1.0
        for si, sj in self.POINT_LABEL_SIGNS:
            off = np.zeros(3)
            off[i], off[j] = si * 0.04 * self.c.region.size, sj * 0.04 * self.c.region.size
            label = self._label(layer.name_tex, P + off, opacity=opacity, away_from=anchor)
            if not arrows:
                return label
            distance = min(self._label_to_segment(label, a, b) for a, b in arrows)
            if distance > 0:
                return label
            if distance > best_distance:
                best, best_distance = label, distance
        return best

    def _arrows_at(self, P):
        """Screen segments (tail, tip) of the view's field-vector arrows whose tail is at ``P``."""
        tol = 1e-9 * self.c.region.size
        segments = []
        for layer in self.c.layers:
            if layer.kind != "vectors":
                continue
            for start, d, length in zip(layer.starts, layer.directions, layer.lengths,
                                        strict=True):
                if np.linalg.norm(start - P) <= tol:
                    ends = self._project([self.map.one(start), self.map.one(start + d * length)])
                    segments.append((ends[0], ends[1]))
        return segments

    #: how far (scene units) a label's box must stay from an arrow at its point
    LABEL_ARROW_PAD = 0.08

    def _label_to_segment(self, label, a, b):
        """Distance on screen from the segment ``a``–``b`` to ``label``'s box grown by
        LABEL_ARROW_PAD: positive when clear of it, otherwise minus the depth of the overlap
        (measured from the box's centre, so the least-covered candidate wins)."""
        c = self._project(label.get_center())[0]
        half = np.array([label.width, label.height]) / 2 + self.LABEL_ARROW_PAD
        ts = np.linspace(0.0, 1.0, 64)[:, None]
        pts = a + (b - a) * ts
        # distance from each segment point to the box (0 inside), per axis
        outside = np.maximum(np.abs(pts - c) - half, 0.0)
        gap = np.linalg.norm(outside, axis=1).min()
        if gap > 0:
            return float(gap)
        return -float((half - np.abs(pts - c)).clip(min=0).min(axis=1).max())

    def legend(self):
        m = self.m
        rows = []
        swatch_color = {"vectors": self.p.magnitude_ramp[-1], "lines": self.p.lines,
                        "equipotentials": self.p.equipotentials, "force": self.p.force,
                        "point": self.p.point}
        k = self.k                  # the legend scales as a block (design D6)
        for entry in self.c.legend:
            text = self._legend_text(entry.parts)
            # the swatch has its layer's width and opacity (design D6)
            w, o = entry.style.width, entry.style.opacity
            if entry.kind == "vectors":
                swatch = m.Line(m.LEFT * 0.2 * k, m.RIGHT * 0.2 * k, stroke_width=6 * w)
                swatch.set_color(m.color_gradient(list(self.p.magnitude_ramp), 2))
                swatch.set_stroke(opacity=o)
            elif entry.kind == "point":
                swatch = m.Dot(radius=0.06 * k, color=self.p.point).set_opacity(o)
            else:
                swatch = m.Line(m.LEFT * 0.2 * k, m.RIGHT * 0.2 * k, stroke_width=6 * w,
                                color=swatch_color[entry.kind]).set_stroke(opacity=o)
            rows.append(m.VGroup(swatch, text).arrange(m.RIGHT, buff=0.15 * k))
        if not rows:
            return None
        group = m.VGroup(*rows).arrange(m.DOWN, aligned_edge=m.LEFT, buff=0.12 * k)
        return group

    def _legend_text(self, parts):
        """``rich_text``, with long prose wrapped onto more lines (words only break at spaces)."""
        m = self.m
        size = LEGEND_SIZE * self.k
        max_width = min(LEGEND_MAX_WIDTH * self.k, LEGEND_MAX_FRAME * m.config.frame_width)
        text = rich_text(parts, size, self.p.text)
        if text.width <= max_width or any(kind != "text" for kind, _ in parts):
            return text
        words = " ".join(content for _, content in parts).split()
        lines, current = [], []
        for word in words:
            trial = [*current, word]
            if current and rich_text([("text", " ".join(trial))], size,
                                     self.p.text).width > max_width:
                lines.append(current)
                trial = [word]
            current = trial
        lines.append(current)
        rows = [rich_text([("text", " ".join(line))], size, self.p.text) for line in lines]
        return m.VGroup(*rows).arrange(m.DOWN, aligned_edge=m.LEFT, buff=0.08 * self.k)

    # -- the plot around the title and legend (design D6) -----------------------------------------
    def _rotation(self):
        """The 3D camera's rotation, as Cairo's ThreeDCamera builds it from the view's angles."""
        from manim.utils.space_ops import rotation_about_z, rotation_matrix

        phi, theta = (np.radians(a) for a in self.c.camera)
        return rotation_matrix(-phi, self.m.RIGHT) @ rotation_about_z(-theta - np.pi / 2)

    def _project(self, points):
        """Scene points → screen (frame) coordinates: unchanged in 2D; in 3D the projection of
        Cairo's ThreeDCamera at its starting state (zoom 1, centred, plain perspective)."""
        points = np.asarray(points, dtype=float).reshape(-1, 3)
        if not self.three_d:
            return points[:, :2]
        q = points @ self._rotation().T
        depth = np.minimum(q[:, 2], 0.99 * FOCAL_DISTANCE)      # never behind the camera
        return q[:, :2] * (FOCAL_DISTANCE / (FOCAL_DISTANCE - depth))[:, None]

    def _screen_box(self, geometry, labels):
        """(left, right, bottom, top) on screen of ``geometry`` and ``labels`` (labels face the
        camera, so their box is their size around their projected centre)."""
        boxes = []
        pts = [mob.get_all_points() for mob in geometry]
        pts = [p for p in pts if len(p)]
        if pts:
            xy = self._project(np.vstack(pts))
            boxes.append((*xy.min(axis=0), *xy.max(axis=0)))
        for lab in labels:
            x, y = self._project(lab.get_center())[0]
            boxes.append((x - lab.width / 2, y - lab.height / 2, x + lab.width / 2,
                          y + lab.height / 2))
        if not boxes:
            return None
        b = np.array(boxes)
        return b[:, 0].min(), b[:, 2].max(), b[:, 1].min(), b[:, 3].max()

    @staticmethod
    def _box_overlaps(box, mob, pad):
        left, right, bottom, top = box
        return not (right + pad < mob.get_left()[0] or mob.get_right()[0] + pad < left
                    or top + pad < mob.get_bottom()[1] or mob.get_top()[1] + pad < bottom)

    def _fit(self, geometry, boxed, labels, title, legend):
        """Scale and move the plot into the frame, clear of the title and the legend.

        ``geometry`` (lines, bodies, axes) is scaled about the origin and shifted; ``labels``
        keep their size and only follow with their centres, so text stays at the view's text
        size. The plot's box is ``boxed`` plus the labels: in 2D the whole plot; in 3D the axes,
        bodies and labels (field lines may pass under the legend), and a 3D view is only changed
        when that box overlaps the title or the legend.
        """
        m = self.m
        box = self._screen_box(boxed, labels)
        if box is None:
            return
        half_w, half_h = m.config.frame_width / 2, m.config.frame_height / 2
        left, right = -half_w + MARGIN, half_w - MARGIN
        bottom, top = -half_h + MARGIN, half_h - MARGIN
        if title is not None:
            top = min(top, title.get_bottom()[1] - MARGIN)
        if self.three_d and not any(o is not None and self._box_overlaps(box, o, MARGIN)
                                    for o in (title, legend)):
            return
        self._fit_inside(geometry, boxed, labels, (left, right, bottom, top))
        if legend is not None and self._box_overlaps(self._screen_box(boxed, labels), legend,
                                                     2 * MARGIN):
            # the legend is in the bottom right corner: use its left edge as the right border
            self._fit_inside(geometry, boxed, labels,
                             (left, legend.get_left()[0] - 2 * MARGIN, bottom, top))

    def _fit_inside(self, geometry, boxed, labels, rect):
        """Scale (labels excepted) and shift until the plot's box lies inside ``rect``. Labels do
        not shrink and 3D has perspective, so this repeats until it holds."""
        lo_x, hi_x, lo_y, hi_y = rect
        to_scene = self._rotation().T if self.three_d else np.eye(3)
        for _ in range(FIT_STEPS):
            left, right, bottom, top = self._screen_box(boxed, labels)
            k = min(1.0, (hi_x - lo_x) / (right - left), (hi_y - lo_y) / (top - bottom))
            if k < 1 - 1e-6:
                for mob in geometry:
                    mob.scale(k, about_point=self.m.ORIGIN)
                for lab in labels:
                    anchor = getattr(lab, "fieldlab_anchor", None)
                    if anchor is None:
                        lab.move_to(lab.get_center() * k)
                    else:       # names keep their place beside their body or arrow
                        lab.shift(anchor * (k - 1))
                        lab.fieldlab_anchor = anchor * k
                continue
            shift = np.zeros(3)
            for axis, lo, hi, c_lo, c_hi in ((0, lo_x, hi_x, left, right),
                                             (1, lo_y, hi_y, bottom, top)):
                if c_lo < lo:
                    shift[axis] = lo - c_lo
                elif c_hi > hi:
                    shift[axis] = hi - c_hi
            if np.all(np.abs(shift) < 1e-4):
                return
            shift = to_scene @ shift          # a screen shift as a move in the scene
            for mob in [*geometry, *labels]:
                mob.shift(shift)
            for lab in labels:
                if getattr(lab, "fieldlab_anchor", None) is not None:
                    lab.fieldlab_anchor = lab.fieldlab_anchor + shift

    def _drop_crowded_values(self, layers, names):
        """Leave out potential values that would overlap a name or a value already kept
        (design D3). The smallest |V| come first: those are the outer lines, away from the
        crowded rings around a charge, for positive and negative charges alike. In 3D the overlap
        depends on the camera, so a value closer than its own width to a kept one goes."""
        values = [lab for layer, (_, labs) in zip(self.c.layers, layers, strict=True)
                  if layer.kind == "equipotentials" for lab in labs]
        kept = []
        for value in sorted(values, key=lambda v: abs(v.fieldlab_level)):
            others = [*names, *kept]
            if self.three_d:
                crowded = any(np.linalg.norm(value.get_center() - o.get_center()) < value.width
                              for o in others)
            else:
                crowded = any(self._overlaps(value, o) for o in others)
            if not crowded:
                kept.append(value)
        keep = set(map(id, kept))
        return [(group, [lab for lab in labs if id(lab) in keep]) if layer.kind ==
                "equipotentials" else (group, labs)
                for layer, (group, labs) in zip(self.c.layers, layers, strict=True)]

    @staticmethod
    def _overlaps(a, b, pad=0.08):
        return not (a.get_right()[0] + pad < b.get_left()[0] or b.get_right()[0] + pad
                    < a.get_left()[0] or a.get_top()[1] + pad < b.get_bottom()[1]
                    or b.get_top()[1] + pad < a.get_bottom()[1])

    # -- assembly ---------------------------------------------------------------------------------
    def _set_background(self):
        """The theme's background, whatever the Manim config says, so that ``scene_class()``
        rendered by Manim itself and a refreshed window follow the theme too (design D2)."""
        color = self.p.background
        renderer = self.scene.renderer
        if self.opengl:
            renderer.background_color = color
            return
        camera, color = renderer.camera, self.m.ManimColor(color)
        if color != camera.background_color:
            camera.background_color = color
            camera.init_background()
            camera.reset()

    def build(self, animate: bool, set_camera: bool = True):
        """Add everything to the scene (``animate``: play the build-up, Cairo only).
        ``set_camera=False`` keeps the camera where it is (a refresh of an open window)."""
        m, scene = self.m, self.scene
        animate = animate and not self.opengl
        self._set_background()
        if self.three_d and set_camera:
            phi, theta = self.c.camera
            if self.opengl:
                theta += OPENGL_THETA_OFFSET
            scene.set_camera_orientation(phi=phi * m.DEGREES, theta=theta * m.DEGREES)
        if self.opengl:
            _thin_text_anti_alias(scene.renderer)
        if self.opengl and set_camera:
            # the starting view, which the window's "r" key restores
            scene.fieldlab_start_camera = scene.camera.model_matrix.copy()

        # build every part first, so a 2D plot can be fitted around the title and legend
        axes, axis_labels, ticks = self.axes()
        bodies, body_labels = m.VGroup(), []
        for shape in self.c.bodies:
            group, label = self.body(shape)
            bodies.add(group)
            if label is not None:
                body_labels.append(label)
        looks = self.c.layer_styles or [None] * len(self.c.layers)
        layers = [self.layer(layer, look)
                  for layer, look in zip(self.c.layers, looks, strict=True)]

        title = (rich_text(self.c.title, TITLE_SIZE * self.k, self.p.text) if self.c.title
                 else None)
        if title is not None:
            # a large text size must not push the title out of the frame
            if title.width > m.config.frame_width - 2 * OVERLAY_EDGE:
                title.scale_to_fit_width(m.config.frame_width - 2 * OVERLAY_EDGE)
            title.to_edge(m.UP, buff=OVERLAY_EDGE)
        legend = self.legend()
        if legend is not None:
            room = m.config.frame_height - 2 * OVERLAY_EDGE - MARGIN
            if title is not None:
                room -= title.height + OVERLAY_EDGE
            if legend.height > room:
                legend.scale_to_fit_height(room)
            legend.to_corner(m.DR, buff=OVERLAY_EDGE)
        overlay = [o for o in (title, legend) if o is not None]

        # the parts, for tests and for the window (which looks up the overlay and labels)
        for mob in (*axis_labels, *ticks, *body_labels, *overlay,
                    *(lab for _, labs in layers for lab in labs)):
            mob.fieldlab_text = True
        scene.fieldlab_parts = {"axes": axes, "axis_labels": axis_labels, "bodies": bodies,
                                "body_labels": body_labels, "layers": layers,
                                "title": title, "legend": legend}
        # names: sources, points and forces (values on equipotentials are not names)
        names = body_labels + [lab for layer, (_, labs) in zip(self.c.layers, layers, strict=True)
                               if layer.kind in ("forces", "point") for lab in labs]
        geometry = [axes, bodies, *(g for g, _ in layers)]
        plot_labels = [*axis_labels, *ticks, *body_labels, *(lab for _, labs in layers
                                                             for lab in labs)]
        self._fit(geometry, geometry if not self.three_d else [axes, bodies], plot_labels,
                  title, legend)
        layers = self._drop_crowded_values(layers, names)
        name_labels = body_labels + [lab for _, labs in layers for lab in labs]
        if not self.three_d:
            # tick values are the least important text: drop those under a name or value
            ticks = [t for t in ticks if not any(self._overlaps(t, lab) for lab in name_labels)]
        else:
            # in 3D the overlap depends on the camera: drop ticks right next to a name
            ticks = [t for t in ticks if not any(
                np.linalg.norm(t.get_center() - lab.get_center()) < TICK_CLEARANCE_3D * self.k
                for lab in name_labels)]
        scene.fieldlab_parts["ticks"] = ticks
        scene.fieldlab_parts["layers"] = layers
        scene.fieldlab_parts["values"] = [lab for layer, (_, labs) in zip(self.c.layers, layers,
                                                                          strict=True)
                                          if layer.kind == "equipotentials" for lab in labs]
        # names on top of every line, arrow and surface (design D2): Cairo draws by z_index,
        # OpenGL in scene order, so there they are moved to the end after each layer
        scene.fieldlab_parts["names"] = names
        points = [group for group in bodies if group.fieldlab_point]
        scene.fieldlab_parts["points"] = points
        if not self.opengl:
            for point in points:
                point.set_z_index(POINT_Z_INDEX)
            for name in names:
                name.set_z_index(NAME_Z_INDEX)

        scene.add(axes)
        self._fix_orientation(*axis_labels, *ticks)
        scene.add(*axis_labels, *ticks)
        self._fix_orientation(*body_labels)
        if animate:
            # each body is its own mobject in the scene, so OpenGL can move point charges to
            # the front without drawing them twice
            scene.play(*(m.FadeIn(body) for body in bodies),
                       *(m.FadeIn(lab) for lab in body_labels), run_time=LAYER_SECONDS)
        else:
            scene.add(*bodies, *body_labels)

        self._fix_in_frame(*overlay)

        for group, labels in layers:
            self._fix_orientation(*labels)
            if animate:
                anims = [m.Create(group)] if len(group) else []
                anims += [m.FadeIn(lab) for lab in labels]
                if anims:
                    scene.play(*anims, run_time=LAYER_SECONDS)
            else:
                scene.add(group, *labels)
            if self.opengl:
                shown = set(map(id, scene.mobjects))
                scene.bring_to_front(*(mob for mob in (*points, *names) if id(mob) in shown))

        if animate:
            if overlay:
                scene.play(*(m.FadeIn(o) for o in overlay), run_time=0.6)
            if self.three_d:
                scene.begin_ambient_camera_rotation(rate=2 * np.pi / ORBIT_SECONDS)
                scene.wait(ORBIT_SECONDS)
                scene.stop_ambient_camera_rotation()
            else:
                scene.wait(1.0)
        else:
            scene.add(*overlay)
