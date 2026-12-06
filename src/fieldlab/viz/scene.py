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

TITLE_SIZE = 30
LEGEND_SIZE = 20
LABEL_SIZE = 26
TICK_SIZE = 16
ORBIT_SECONDS = 8.0
#: Anti-aliasing margin for text under OpenGL (pixels). OpenGL widens every filled shape by
#: Manim's 1.5, which makes small glyphs look bold; 0.25 is close to Cairo's letter weight, and 0
#: loses thin strokes such as minus signs.
OPENGL_TEXT_ANTI_ALIAS = 0.25
#: OpenGL's camera angle θ is measured from a different axis than Cairo's (degrees to add).
OPENGL_THETA_OFFSET = 90.0
LAYER_SECONDS = 1.2
#: Legend rows wider than this (scene units) are wrapped onto more lines.
LEGEND_MAX_WIDTH = 4.6
#: Free space kept at the frame edges and between the plot, the title and the legend.
MARGIN = 0.25
#: In 3D, tick values closer than this (scene units) to a name label are left out.
TICK_CLEARANCE_3D = 0.5


def rich_text(parts, font_size: float = LEGEND_SIZE, color: str = style.TEXT_COLOR):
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


def _outlined(m, mob):
    """A dark outline behind a label, so it stays readable over lines and arrows (Cairo only:
    under OpenGL a stroke behind the fill is drawn over it and hides the letters)."""
    if not _uses_opengl(m):
        mob.set_stroke(m.config.background_color, width=4, background=True)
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

        def construct(self):
            computed = view.compute()
            self.fieldlab_view = computed
            builder = _Builder(m, computed, self, three_d)
            builder.build(animate=type(self).animate_layers)

    FieldLabScene.__name__ = "FieldLabScene"
    return FieldLabScene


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

    # -- helpers ----------------------------------------------------------------------------------
    def _label(self, tex, at, size=LABEL_SIZE, color=style.TEXT_COLOR, opacity=1.0):
        from fieldlab.viz.tex import serbian_tex_template

        mob = self.m.MathTex(tex, tex_template=serbian_tex_template(), font_size=size,
                             color=color)
        mob.move_to(self.map.one(at))
        mob.set_opacity(opacity)
        return _outlined(self.m, mob)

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
        return tri

    def _arrow(self, start, vector, color, width, opacity=1.0, tip=0.18):
        s, e = self.map.one(start), self.map.one(np.asarray(start) + vector)
        length = np.linalg.norm(e - s)
        if length == 0:
            return None
        return self.m.Arrow(s, e, buff=0, stroke_width=width, color=color,
                            max_tip_length_to_length_ratio=min(0.5, tip / length),
                            max_stroke_width_to_length_ratio=1e3).set_opacity(opacity)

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
            group.add(m.Arrow(self.map.one(a), self.map.one(b), buff=0, stroke_width=2,
                              color=style.AXES_COLOR, max_tip_length_to_length_ratio=0.03))
            for t, text in zip(axis.ticks, axis.tick_labels, strict=True):
                p = origin.copy()
                p[axis.index] = t
                q = self.map.one(p)
                label_it = not self._on_a_body(q) and not (t == 0 and axis is not c.axes[0])
                other = 1 if (self.three_d and axis.index == 0) or (
                    not self.three_d and axis is c.axes[0]) else 0
                off = np.zeros(3)
                off[other] = -tick
                group.add(m.Line(q - off, q + off, stroke_width=2, color=style.AXES_COLOR))
                if not label_it:
                    continue    # "0" once at the origin; nothing hidden under a charge
                lab = _outlined(m, m.MathTex(text, font_size=TICK_SIZE, color=style.AXES_COLOR))
                lab.move_to(q + 3.5 * off)
                ticks.append(lab)
            end = self.map.one(b)
            direction = end - self.map.one(a)
            direction /= np.linalg.norm(direction)
            lab = m.MathTex(axis.label_tex, font_size=TICK_SIZE + 4, color=style.AXES_COLOR)
            lab.move_to(end + 0.45 * direction)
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
                color = style.charge_color(p.value, p.scale)
                r = self.map.length(p.radius)
                if self.three_d and not shape.faded and p.radius > 0.02 * self.c.region.size * 0.3:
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
                    group.add(self._polyline(pts, style.charge_color(vals[0]), 7, p.opacity))
                else:
                    for k in range(len(pts) - 1):
                        color = style.charge_color((vals[k] + vals[k + 1]) / 2, p.scale)
                        group.add(self._polyline(pts[k:k + 2], color, 7, p.opacity))
            elif isinstance(p, sh.Mesh):
                V = self.map(p.vertices)
                ops = p.face_opacities()
                for tri, value, op in zip(p.triangles, p.values, ops, strict=True):
                    face = m.ThreeDVMobject() if self.three_d else self._vmobject()
                    face.set_points_as_corners([V[tri[0]], V[tri[1]], V[tri[2]], V[tri[0]]])
                    face.set_fill(style.charge_color(value, p.scale), opacity=0.8 * op)
                    face.set_stroke(width=0)
                    group.add(face)
            elif isinstance(p, sh.SolidBall):
                color = style.charge_color(p.value, p.scale)
                mob = m.Sphere(self.map.one(p.center), radius=self.map.length(p.radius),
                               resolution=(16, 24))
                mob.set_fill(color, opacity=p.opacity).set_stroke(width=0)
                group.add(mob)
            elif isinstance(p, sh.FilledDisc):
                color = style.charge_color(p.value, p.scale)
                group.add(m.Circle(radius=self.map.length(p.radius), color=color,
                                   fill_color=color, fill_opacity=p.opacity,
                                   stroke_opacity=p.opacity)
                          .move_to(self.map.one(p.center)))
        if shape.faded:
            group.set_opacity(faded)
        label = None
        if self.c.labels and shape.label_anchor is not None:
            from fieldlab.viz.labels import to_tex

            label = self._label(to_tex(shape.name), shape.label_anchor, opacity=faded)
        return group, label

    def layer(self, layer):
        m = self.m
        group, labels = m.VGroup(), []
        if layer.kind == "vectors":
            for p, d, length, t in zip(layer.starts, layer.directions, layer.lengths, layer.t,
                                       strict=True):
                a = self._arrow(p, d * length, style.magnitude_color(t), 3,
                                tip=0.35 * self.map.length(length))
                if a is not None:
                    group.add(a)
        elif layer.kind == "lines":
            for line in layer.lines:
                group.add(self._polyline(line, style.LINE_COLOR, 2.5))
            size = 0.025 * self.c.region.size * self.c.region.scale
            for pos, d in layer.arrows:
                tri = self._triangle(pos, d * 1e-3 * self.c.region.size, size, style.LINE_COLOR)
                if tri is not None:
                    group.add(tri)
        elif layer.kind == "equipotentials":
            for _, pts in layer.lines:
                group.add(self._polyline(pts, style.EQUIPOTENTIAL_COLOR, 2))
            for pos, text in layer.labels:
                labels.append(self._label(si_tex(text), pos, size=TICK_SIZE + 2,
                                          color=style.EQUIPOTENTIAL_COLOR))
        elif layer.kind == "forces":
            for arrow in layer.arrows:
                if arrow.zero:
                    labels.append(self._label("F = 0", arrow.start + np.array(
                        [0, 0.06 * self.c.region.size, 0]), color=style.FORCE_COLOR))
                    continue
                a = self._arrow(arrow.start, arrow.vector, style.FORCE_COLOR, 8, tip=0.3)
                if a is not None:
                    group.add(a)
                for _, comp in arrow.components:
                    s = self.map.one(arrow.start)
                    e = self.map.one(arrow.start + comp)
                    group.add(m.DashedLine(s, e, stroke_width=4, color=style.FORCE_COLOR))
                    tri = self._triangle(arrow.start + comp, comp,
                                         0.18, style.FORCE_COLOR)
                    if tri is not None:
                        group.add(tri)
                tip = arrow.start + arrow.vector * 1.12
                labels.append(self._label(rf"\vec F_{{{arrow.name_tex}}}", tip,
                                          color=style.FORCE_COLOR))
        elif layer.kind == "point":
            opacity = style.PROJECTION_OPACITY if layer.faded else 1.0
            group.add(m.Dot(self.map.one(layer.position), radius=0.05,
                            color=style.POINT_COLOR).set_opacity(opacity))
            off = np.array([0.04, 0.04, 0.0]) * self.c.region.size
            labels.append(self._label(layer.name_tex, layer.position + off, opacity=opacity))
        return group, labels

    def legend(self):
        m = self.m
        rows = []
        swatch_color = {"vectors": style.MAGNITUDE_RAMP[-1], "lines": style.LINE_COLOR,
                        "equipotentials": style.EQUIPOTENTIAL_COLOR, "force": style.FORCE_COLOR,
                        "point": style.POINT_COLOR}
        for entry in self.c.legend:
            text = self._legend_text(entry.parts)
            if entry.kind == "vectors":
                swatch = m.Line(m.LEFT * 0.2, m.RIGHT * 0.2, stroke_width=6)
                swatch.set_color(m.color_gradient(list(style.MAGNITUDE_RAMP), 2))
            elif entry.kind == "point":
                swatch = m.Dot(radius=0.06, color=style.POINT_COLOR)
            else:
                swatch = m.Line(m.LEFT * 0.2, m.RIGHT * 0.2, stroke_width=6,
                                color=swatch_color[entry.kind])
            rows.append(m.VGroup(swatch, text).arrange(m.RIGHT, buff=0.15))
        if not rows:
            return None
        group = m.VGroup(*rows).arrange(m.DOWN, aligned_edge=m.LEFT, buff=0.12)
        return group

    def _legend_text(self, parts):
        """``rich_text``, with long prose wrapped onto more lines (words only break at spaces)."""
        m = self.m
        text = rich_text(parts, LEGEND_SIZE)
        if text.width <= LEGEND_MAX_WIDTH or any(kind != "text" for kind, _ in parts):
            return text
        words = " ".join(content for _, content in parts).split()
        lines, current = [], []
        for word in words:
            trial = [*current, word]
            if current and rich_text([("text", " ".join(trial))], LEGEND_SIZE).width \
                    > LEGEND_MAX_WIDTH:
                lines.append(current)
                trial = [word]
            current = trial
        lines.append(current)
        rows = [rich_text([("text", " ".join(line))], LEGEND_SIZE) for line in lines]
        return m.VGroup(*rows).arrange(m.DOWN, aligned_edge=m.LEFT, buff=0.08)

    def _fit(self, content, title, legend):
        """Scale and move the 2D plot into the frame, clear of the title and the legend."""
        m = self.m
        if not len(content):
            return
        half_w, half_h = m.config.frame_width / 2, m.config.frame_height / 2
        left, right = -half_w + MARGIN, half_w - MARGIN
        bottom, top = -half_h + MARGIN, half_h - MARGIN
        if legend is not None:
            left = max(left, legend.get_right()[0] + 2 * MARGIN)
        if title is not None:
            top = min(top, title.get_bottom()[1] - MARGIN)
        k = min(1.0, (right - left) / content.width, (top - bottom) / content.height)
        if k < 1.0:
            content.scale(k, about_point=m.ORIGIN)
        shift = np.zeros(3)
        for axis, lo, hi in ((0, left, right), (1, bottom, top)):
            c_lo, c_hi = content.get_corner(m.DL)[axis], content.get_corner(m.UR)[axis]
            if c_lo < lo:
                shift[axis] = lo - c_lo
            elif c_hi > hi:
                shift[axis] = hi - c_hi
        content.shift(shift)

    @staticmethod
    def _overlaps(a, b, pad=0.08):
        return not (a.get_right()[0] + pad < b.get_left()[0] or b.get_right()[0] + pad
                    < a.get_left()[0] or a.get_top()[1] + pad < b.get_bottom()[1]
                    or b.get_top()[1] + pad < a.get_bottom()[1])

    # -- assembly ---------------------------------------------------------------------------------
    def build(self, animate: bool, set_camera: bool = True):
        """Add everything to the scene (``animate``: play the build-up, Cairo only).
        ``set_camera=False`` keeps the camera where it is (a refresh of an open window)."""
        m, scene = self.m, self.scene
        animate = animate and not self.opengl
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
        layers = [self.layer(layer) for layer in self.c.layers]

        title = rich_text(self.c.title, TITLE_SIZE).to_edge(m.UP, buff=0.3) \
            if self.c.title else None
        legend = self.legend()
        if legend is not None:
            legend.to_corner(m.UL, buff=0.3)
            if title is not None and legend.get_top()[1] > title.get_bottom()[1] - 0.1:
                legend.shift(m.DOWN * (legend.get_top()[1] - title.get_bottom()[1] + 0.15))
        overlay = [o for o in (title, legend) if o is not None]

        name_labels = body_labels + [lab for _, labs in layers for lab in labs]
        # the parts, for tests and for the window (which looks up the overlay and labels)
        for mob in (*axis_labels, *ticks, *body_labels, *overlay,
                    *(lab for _, labs in layers for lab in labs)):
            mob.fieldlab_text = True
        scene.fieldlab_parts = {"axes": axes, "axis_labels": axis_labels, "bodies": bodies,
                                "body_labels": body_labels, "layers": layers,
                                "title": title, "legend": legend}
        if not self.three_d:
            self._fit(m.VGroup(axes, *axis_labels, *ticks, bodies, *body_labels,
                               *(m.VGroup(g, *labs) for g, labs in layers)), title, legend)
            # tick values are the least important text: drop those under a name or value
            ticks = [t for t in ticks if not any(self._overlaps(t, lab) for lab in name_labels)]
        else:
            # in 3D the overlap depends on the camera: drop ticks right next to a name
            ticks = [t for t in ticks if not any(
                np.linalg.norm(t.get_center() - lab.get_center()) < TICK_CLEARANCE_3D
                for lab in name_labels)]
        scene.fieldlab_parts["ticks"] = ticks

        scene.add(axes)
        self._fix_orientation(*axis_labels, *ticks)
        scene.add(*axis_labels, *ticks)
        self._fix_orientation(*body_labels)
        if animate:
            scene.play(m.FadeIn(bodies), *(m.FadeIn(lab) for lab in body_labels),
                       run_time=LAYER_SECONDS)
        else:
            scene.add(bodies, *body_labels)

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
