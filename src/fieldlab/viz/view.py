"""View: the drawing of a System, its layers, preview and render (design D2, D11, D12).

A view is declarative: each layer method checks its arguments and records a small spec. The
geometry is computed from the system *as it is* when the view is shown or rendered
(:meth:`View.compute`, manim-free), and only then turned into a Manim scene (:mod:`.scene`).
"""

from __future__ import annotations

import shutil
import sys
import warnings
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from fieldlab.errors import FieldLabWarning, InvalidInputError, ReferenceRequiredError
from fieldlab.physics.electrostatics.system import REFERENCE_MESSAGE
from fieldlab.symbolic import as_point
from fieldlab.viz import labels, online, render_folder, require_manim, shapes, style
from fieldlab.viz.geometry import contours, forces, lines, vectors
from fieldlab.viz.region import (
    AXES,
    Plane,
    Region,
    auto_region,
    choose_unit,
    explicit_region,
    nice_ticks,
    parse_plane,
)
from fieldlab.viz.sampling import FieldSampler

QUALITIES = {"low": "low_quality", "medium": "medium_quality", "high": "high_quality"}
#: suffix → the format Manim renders in (an SVG is drawn from the finished still, see .svg)
FORMATS = {".mp4": "mp4", ".gif": "gif", ".png": "png", ".svg": "png"}
STILLS = (".png", ".svg")
DEFAULT_CAMERA = (70.0, -60.0)   # (phi, theta) in degrees: oblique, all three axes visible


# -- layer specs ----------------------------------------------------------------------------------
@dataclass(frozen=True)
class VectorsSpec:
    at: np.ndarray | None
    density: int | None
    width: float = 1.0
    opacity: float = 1.0

    def call(self, view) -> str:
        """The call that adds this layer, with the arguments that differ from the defaults
        (remove-layers design D3)."""
        args = []
        if self.at is not None:
            n = len(self.at)
            args.append(f"at=[{n} point{'s' if n != 1 else ''}]")
        if self.density is not None:
            args.append(f"density={self.density}")
        return _call("field_vectors", args, self.width, self.opacity, 1.0)


@dataclass(frozen=True)
class LinesSpec:
    count: int | None
    plane: Plane | None
    width: float = 1.0
    opacity: float = 1.0

    def call(self, view) -> str:
        args = [f"count={self.count}"] if self.count is not None else []
        if self.plane is not None:
            args.append(f'plane="{self.plane}"')
        return _call("field_lines", args, self.width, self.opacity, style.FIELD_OPACITY)


@dataclass(frozen=True)
class EquipotentialsSpec:
    levels: int | tuple[float, ...]
    plane: Plane | None
    labels: bool
    width: float = 1.0
    opacity: float = 1.0

    def call(self, view) -> str:
        args = []
        if isinstance(self.levels, int):
            if self.levels != contours.DEFAULT_LEVELS:
                args.append(f"levels={self.levels}")
        else:
            args.append("levels=[" + ", ".join(f"{v:g}" for v in self.levels) + "]")
        if view.plane is None and self.plane != parse_plane("z=0", "plane"):
            args.append(f'plane="{self.plane}"')
        if self.labels:
            args.append("labels=True")
        return _call("equipotentials", args, self.width, self.opacity, style.FIELD_OPACITY)


@dataclass(frozen=True)
class ForcesSpec:
    on: tuple | None
    components: bool
    width: float = 1.0
    opacity: float = 1.0

    def call(self, view) -> str:
        args = []
        if self.on is not None:
            names = [view.system.name_of(src) for src in self.on]
            args.append("on=" + (names[0] if len(names) == 1 else "[" + ", ".join(names) + "]"))
        if self.components:
            args.append("components=True")
        return _call("forces", args, self.width, self.opacity, 1.0)


@dataclass(frozen=True)
class PointSpec:
    at: np.ndarray
    name: str
    opacity: float = 1.0

    def call(self, view) -> str:
        at = "(" + ", ".join(f"{c:g}" for c in self.at) + ")"
        return _call("point", [at, f'"{self.name}"'], 1.0, self.opacity, 1.0)


def _call(method: str, args: list[str], width: float, opacity: float, default_opacity: float):
    """``method(args, width=..., opacity=...)``, leaving out a default width and opacity."""
    if width != 1.0:
        words = [w for w, f in style.LINE_WIDTHS.items() if f == width]
        args = [*args, f'width="{words[0]}"' if words else f"width={width:g}"]
    if opacity != default_opacity:
        args = [*args, f"opacity={opacity:g}"]
    return f"{method}({', '.join(args)})"


#: The layer methods and the specs they add (``View.remove``).
LAYER_KINDS = {"field_vectors": VectorsSpec, "field_lines": LinesSpec,
               "equipotentials": EquipotentialsSpec, "forces": ForcesSpec, "point": PointSpec}


@dataclass
class PointLayer:
    position: np.ndarray
    name: str
    name_tex: str
    faded: bool = False
    kind: str = "point"


@dataclass(frozen=True)
class LayerStyle:
    """A layer's look (design D5): its line-width factor (1 = the default look) and opacity."""

    width: float = 1.0
    opacity: float = 1.0


# -- computed view --------------------------------------------------------------------------------
def _reach_past_point_arrows(axes, layers, region):
    """Axes whose end lies AXIS_ARROW_GAP beyond the tips of the arrows at given points, where
    a tip would otherwise reach the end or past it (longer-point-arrows D6). Ticks stay."""
    tips = [layer.starts + layer.directions * layer.lengths[:, None] for layer in layers
            if layer.kind == "vectors" and layer.tip_length is not None and len(layer.starts)]
    if not tips:
        return axes
    tips = np.vstack(tips)
    gap = style.AXIS_ARROW_GAP * region.size
    for axis in axes:
        reach = float(tips[:, axis.index].max()) + gap
        if reach > axis.hi:
            axis.hi = reach
    return axes


@dataclass
class Axis:
    """One drawn axis: its index (0, 1, 2), range in metres, ticks (metres) and tick labels."""

    index: int
    lo: float
    hi: float
    ticks: np.ndarray
    tick_labels: list[str]
    label_tex: str


@dataclass
class LegendEntry:
    parts: list[tuple[str, str]]
    kind: str            # "vectors", "lines", "equipotentials", "force", "point"
    style: LayerStyle = LayerStyle()


@dataclass
class ComputedView:
    """Everything a scene needs, in metres; no manim objects."""

    region: Region
    plane: Plane | None
    unit: tuple[str, float]
    axes: list[Axis]
    bodies: list
    layers: list
    title: list[tuple[str, str]] | None
    legend: list[LegendEntry]
    labels: bool
    camera: tuple[float, float]
    alphabet: str
    text_scale: float = 1.0
    #: the colours to draw in (``view.theme``)
    palette: style.Palette = style.SCREEN
    #: one per layer, in the order of ``layers``
    layer_styles: list[LayerStyle] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


class View:
    """The drawing of a :class:`~fieldlab.System`: create it with ``System.view()``.

    Example (book problem 4, chapter 1)::

        from fieldlab import PointCharge, System
        from fieldlab.units import m, pC
        a = 0.2 * m
        s = System()
        s.add(PointCharge(20 * pC, at=(-a, 0, 0), name="Q1"))
        s.add(PointCharge(20 * pC, at=(a, 0, 0), name="Q2"))
        q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * a, 0), name="Q3"))
        view = s.view()
        view.field_lines().forces(on=q3)
        view.show()                          # quick preview image
        view.render("zadatak_004.mp4")       # video: layers appear, then the camera orbits

    Each layer is one call (``field_vectors``, ``field_lines``, ``equipotentials``, ``forces``,
    ``point``) and returns the view, so calls can be chained. The bodies are always drawn.
    On-screen words are in Serbian Cyrillic; ``System.view(alphabet="latin")`` or
    ``fieldlab.settings.alphabet = "latin"`` switches to Serbian Latin. Names and formulas stay in
    Latin letters.

    Text is drawn at the medium size; ``System.view(text_size="large")`` (or ``"small"``, or a
    number from 0.5 to 3) scales all of it, and ``fieldlab.settings.text_size`` sets the default.
    ``view.text_size = "large"`` changes it later, for example before ``refresh()`` in the window.

    Colours are for a screen (light on black). ``System.view(theme="print")`` draws on white with
    black text and darker colours, for exams and handouts; ``fieldlab.settings.theme`` sets the
    default and ``view.theme = "print"`` changes it later. ``view.render("slika.svg")`` writes a
    vector image that scales without blur in a document.
    """

    def __init__(self, system, *, cross_section=None, region=None, legend: bool = True,
                 labels: bool = True, axes: bool = True, show_title: bool = True,
                 alphabet: str | None = None, text_size: str | float | None = None,
                 theme: str | None = None):
        if not online.connected():      # a web page draws without Manim
            require_manim()
        self.system = system
        self._check_not_empty()
        self._show_axes = _check_switch("axes", axes)
        self._show_legend = _check_switch("legend", legend)
        self._show_labels = _check_switch("labels", labels)
        self._show_title = _check_switch("show_title", show_title)
        self.plane = None if cross_section is None else parse_plane(cross_section)
        self._region = None if region is None else explicit_region(region)
        self.alphabet = style.resolve_alphabet(alphabet)
        self._text_scale = style.resolve_text_size(text_size)
        self._theme = style.resolve_theme(theme)
        self._title: str | None = None
        self._camera = DEFAULT_CAMERA
        self.layers: list = []

    def __repr__(self) -> str:
        """The system it draws and its layers, as the calls that added them (design D3)."""
        n = len(self.system.sources)
        where = ("in 3D" if self.plane is None else f"in the cross-section {self.plane}")
        missing = [name for name, shown in (("axes", self._show_axes),
                                            ("legend", self._show_legend),
                                            ("names", self._show_labels),
                                            ("title", self._show_title)) if not shown]
        if missing:
            where += " without " + " or ".join([", ".join(missing[:-1]), missing[-1]]
                                               if len(missing) > 1 else missing)
        head = f"View of {n} source{'s' if n != 1 else ''} {where}"
        if not self.layers:
            return (f"{head}: no layers (add them with field_vectors(), field_lines(), "
                    "equipotentials(), forces() or point())")
        return head + ", layers:\n" + "\n".join(f"  {spec.call(self)}" for spec in self.layers)

    # -- options ----------------------------------------------------------------------------------
    def _check_not_empty(self):
        if not self.system.sources:
            raise InvalidInputError(
                "the system has no sources to draw; add sources with System.add(...) first, "
                "then call System.view()"
            )

    @property
    def text_size(self) -> float:
        """The factor all text is drawn at: 1 is medium, 0.8 small, 1.25 large."""
        return self._text_scale

    @text_size.setter
    def text_size(self, value: str | float) -> None:
        self._text_scale = style.text_scale(value)

    @property
    def theme(self) -> str:
        """The colours the view is drawn in: ``"screen"`` (light on black) or ``"print"`` (dark
        on white, for paper). Set it to change the colours of everything drawn afterwards."""
        return self._theme

    @theme.setter
    def theme(self, value: str) -> None:
        self._theme = style.check_theme(value)

    @property
    def axes(self) -> bool:
        """Whether the axes are drawn (with their ticks, tick values and labels). Set it to
        ``False`` to leave them out, for example ``view.axes = False`` and then ``refresh()`` in
        the window's prompt (or the key ``a`` in the window)."""
        return self._show_axes

    @axes.setter
    def axes(self, value: bool) -> None:
        self._show_axes = _check_switch("axes", value)

    @property
    def legend(self) -> bool:
        """Whether the legend is drawn. Set it to ``False`` to leave it out, for example
        ``view.legend = False`` and then ``refresh()`` in the window's prompt (or the key ``l`` in
        the window)."""
        return self._show_legend

    @legend.setter
    def legend(self, value: bool) -> None:
        self._show_legend = _check_switch("legend", value)

    @property
    def labels(self) -> bool:
        """Whether the bodies' names are drawn. Set it to ``False`` to leave them out, for example
        ``view.labels = False`` and then ``refresh()`` in the window's prompt (or the key ``n`` in
        the window)."""
        return self._show_labels

    @labels.setter
    def labels(self, value: bool) -> None:
        self._show_labels = _check_switch("labels", value)

    @property
    def show_title(self) -> bool:
        """Whether the title is drawn (the one set with ``title(...)``, or a cross-section's
        default one). Turning it off keeps the text, so turning it on shows the same title again:
        ``view.show_title = False`` and then ``refresh()`` in the window's prompt (or the key
        ``t`` in the window)."""
        return self._show_title

    @show_title.setter
    def show_title(self, value: bool) -> None:
        self._show_title = _check_switch("show_title", value)

    def title(self, text: str) -> View:
        """Set the title shown at the top, exactly as written (Cyrillic or Latin); parts between
        ``$`` signs are typeset as formulas, e.g. ``"Сила на $Q_3$"``."""
        if not isinstance(text, str):
            raise InvalidInputError(f"title must be a string; got {text!r}")
        self._title = text
        return self

    def camera(self, phi: float = DEFAULT_CAMERA[0], theta: float = DEFAULT_CAMERA[1]) -> View:
        """Camera angles in degrees: ``phi`` from the z axis, ``theta`` around it.
        ``camera(phi=0, theta=-90)`` looks from above with x to the right and y up."""
        if self.plane is not None:
            raise InvalidInputError(
                "a cross-section is always shown face-on, so it has no camera angle; use "
                "camera(...) with a 3D view (System.view() without cross_section)"
            )
        self._camera = (float(phi), float(theta))
        return self

    # -- region -----------------------------------------------------------------------------------
    def current_region(self) -> Region:
        if self._region is not None:
            return self._region
        return auto_region(shapes.extent_points(self.system.sources))

    def _points(self, at, what: str) -> np.ndarray:
        if isinstance(at, np.ndarray) and at.ndim == 2:
            return np.asarray(at, dtype=float)
        if not isinstance(at, list | tuple) or not at:
            raise InvalidInputError(f"{what} must be a list of points, for example "
                                    f"[(0, a, 0)]; got {at!r}")
        pts = []
        for i, p in enumerate(at):
            coords = as_point(p, f"{what}[{i}]")
            pts.append([c.value for c in coords])
        return np.array(pts, dtype=float)

    def _check_reference(self):
        if self.system.reference is None and any(s.infinite for s in self.system.sources):
            raise ReferenceRequiredError(REFERENCE_MESSAGE)

    # -- compute ----------------------------------------------------------------------------------
    def compute(self) -> ComputedView:
        """The view's geometry for the system as it is now (no manim objects)."""
        self._check_not_empty()
        region = self.current_region()
        sampler = FieldSampler(self.system, region)
        center = shapes.system_center(self.system.sources)
        q_max = max((abs(s.Q) for s in self.system.sources
                     if s.body == "PointCharge"), default=None)
        bodies = []
        for s in self.system.sources:
            shape = shapes.body_shape(s, self.system.name_of(s), region, q_max=q_max,
                                      center=center)
            if self.plane is not None:
                shape = shapes.cut_shape(shape, self.plane, region)
            bodies.append(shape)

        layers, legend, styles = [], [], []
        ctx = _Context(sampler, region, bodies, q_max)
        for spec in self.layers:
            layer, entries = self._compute_layer(spec, ctx)
            look = LayerStyle(getattr(spec, "width", 1.0), spec.opacity)
            layers.append(layer)
            styles.append(look)
            legend += [LegendEntry(e.parts, e.kind, look) for e in entries]
        unit = choose_unit(region.size)
        axes = (_reach_past_point_arrows(self._axes(region, unit), layers, region)
                if self._show_axes else [])
        return ComputedView(
            region=region, plane=self.plane, unit=unit,
            axes=axes,
            bodies=bodies, layers=layers,
            title=self._title_parts(unit) if self._show_title else None,
            legend=legend if self.legend else [], labels=self.labels, camera=self._camera,
            alphabet=self.alphabet, text_scale=self._text_scale, layer_styles=styles,
            palette=style.THEMES[self._theme],
        )

    def _compute_layer(self, spec, ctx):
        """One layer's geometry and its legend entries."""
        if isinstance(spec, VectorsSpec):
            layer = vectors.field_vectors(ctx.sampler, ctx.region, density=spec.density,
                                          at=spec.at, exact_E=self.system.E, plane=self.plane)
            self._projection_warning(layer.out_of_plane, "field vectors")
            return layer, [LegendEntry(self._text("vectors"), "vectors")]
        if isinstance(spec, LinesSpec):
            layer = lines.field_lines(ctx.sampler, ctx.region, ctx.bodies, count=spec.count,
                                      plane=self.plane, cut_plane=spec.plane, q_max=ctx.q_max)
            self._projection_warning(layer.out_of_plane, "field lines")
            return layer, [LegendEntry(self._text("lines"), "lines")]
        if isinstance(spec, EquipotentialsSpec):
            explicit = not isinstance(spec.levels, int)
            if spec.labels or explicit:
                self._check_reference()
            referenced = not (self.system.reference is None
                              and any(s.infinite for s in self.system.sources))
            layer = contours.equipotentials(ctx.sampler, ctx.region, spec.plane,
                                            levels=spec.levels, labels=spec.labels,
                                            section=self.plane is not None,
                                            referenced=referenced,
                                            avoid=[b.label_anchor for b in ctx.bodies
                                                   if b.label_anchor is not None])
            return layer, [LegendEntry(self._text("equipotentials"), "equipotentials")]
        if isinstance(spec, ForcesSpec):
            targets = (spec.on if spec.on is not None
                       else tuple(s for s in self.system.sources if not s.infinite))
            for src in targets:
                self.system._check_force_target(src)
            layer = forces.force_arrows(self.system, list(targets), ctx.region,
                                        components=spec.components, plane=self.plane)
            entries = [LegendEntry(self._text("force", name=a.name_tex), "force")
                       for a in layer.arrows]
            return layer, entries
        if isinstance(spec, PointSpec):
            self._check_in_region(spec.at, spec.name, ctx.region)
            layer = PointLayer(spec.at.copy(), spec.name, labels.to_tex(spec.name))
            if self.plane is not None:
                d = abs(self.plane.distance(spec.at.reshape(1, 3))[0])
                layer.faded = d > 1e-9 * ctx.region.size
                layer.position = self.plane.project(spec.at.reshape(1, 3))[0]
            return layer, [LegendEntry(self._text("point", name=layer.name_tex), "point")]
        raise TypeError(f"unknown layer {spec!r}")  # pragma: no cover

    def _projection_warning(self, ratio: float, what: str) -> None:
        if self.plane is not None and ratio > 0.01:
            warnings.warn(
                f"the drawn {what} are a projection onto the cross-section {self.plane}: the "
                f"field has a part perpendicular to the plane (up to {100 * ratio:.0f}% of |E|), "
                "because the plane is not a plane of symmetry of the system",
                FieldLabWarning, stacklevel=4,
            )

    # -- layers -----------------------------------------------------------------------------------
    def field_vectors(self, at=None, density: int | None = None, width="normal",
                      opacity=1.0) -> View:
        """Arrows of the electric field E: on a grid that fills the region (``density`` arrows
        per axis), or at the given points ``at=[(x, y, z), ...]``. Length and colour show |E|
        (log scale). At given points the strongest arrow is the longest, the others are measured
        against it, and an axis is drawn longer if an arrow reaches its end. Grid points on or
        very near a body are left out. ``width`` and ``opacity``
        set the layer's look (see :meth:`field_lines`)."""
        look = _layer_style(width, opacity)
        pts = None
        if at is not None:
            pts = self._points(at, "at")
            self.system.E(pts)          # same error as System.E for a point on a body
        if density is not None and (not isinstance(density, int) or density < 2):
            raise InvalidInputError(f"density must be a whole number of at least 2; "
                                    f"got {density!r}")
        self.layers.append(VectorsSpec(pts, density, *look))
        return self

    def field_lines(self, count: int | None = None, plane=None, width="normal",
                    opacity=style.FIELD_OPACITY) -> View:
        """Field lines from the charges, ``count`` of them from the body with the largest charge
        and proportionally fewer from the others. In a 3D view, ``plane="z=0"`` starts them only
        in that plane. Arrowheads show the direction of E.

        ``width`` is ``"thin"``, ``"normal"`` or ``"thick"`` (0.6, 1 and 1.6 times the default
        width) or a number from 0.25 to 4; ``opacity`` is a number greater than 0 and at most 1
        (1 is solid), for example ``view.field_lines(width="thin", opacity=0.5)``. Field lines and
        equipotentials are drawn at 0.7 by default, so the charges and forces stand out, and the
        other layers solid. Every call adds a layer, so the same kind of layer can be drawn twice
        with different looks."""
        look = _layer_style(width, opacity)
        if count is not None and (not isinstance(count, int) or count < 1):
            raise InvalidInputError(f"count must be a positive whole number; got {count!r}")
        cut = None
        if plane is not None:
            if self.plane is not None:
                raise InvalidInputError(
                    "in a cross-section the field lines already start in its plane; leave out "
                    "plane=..."
                )
            cut = parse_plane(plane, "plane")
        self.layers.append(LinesSpec(count, cut, *look))
        return self

    def forces(self, on=None, components: bool = False, width="normal", opacity=1.0) -> View:
        """Force arrows from ``System.force_on``: on one source, a list of sources, or (default)
        every finite source. Arrows share one scale; ``components=True`` also draws the x, y, z
        components as dashed arrows. ``width`` and ``opacity`` set the layer's look, labels
        included (see :meth:`field_lines`)."""
        look = _layer_style(width, opacity)
        targets = None
        if on is not None:
            targets = tuple(on) if isinstance(on, list | tuple) else (on,)
            for src in targets:
                self.system._check_force_target(src)
        self.layers.append(ForcesSpec(targets, bool(components), *look))
        return self

    def point(self, at, name: str, opacity=1.0) -> View:
        """Mark a point with a small dot and a label, for example ``view.point((a, 0, 0), "A")``.
        Trailing digits in the name are shown as subscripts. ``opacity`` is a number greater than
        0 and at most 1 (1 is solid), for the dot and its name."""
        opacity = style.check_opacity(opacity)
        if not isinstance(name, str) or not name:
            raise InvalidInputError(f"a point needs a name such as \"A\"; got {name!r}")
        coords = as_point(at, f"point {name}")
        pos = np.array([c.value for c in coords], dtype=float)
        self._check_in_region(pos, name, self.current_region())
        self.layers.append(PointSpec(pos, name, opacity))
        return self

    def _check_in_region(self, pos, name, region):
        axes = (0, 1, 2) if self.plane is None else self.plane.in_plane
        if not region.contains(pos.reshape(1, 3), 1e-12 * region.size, axes)[0]:
            raise InvalidInputError(
                f"point {name} {tuple(float(c) for c in pos)} is outside the view's region "
                f"({region.ranges_text()}); give a larger region with "
                "System.view(region=((x1, x2), (y1, y2), (z1, z2)))"
            )

    def equipotentials(self, levels=contours.DEFAULT_LEVELS, plane=None,
                       labels: bool = False, width="normal",
                       opacity=style.FIELD_OPACITY) -> View:
        """Equipotential lines (V = const) in a plane: the cross-section plane, or in a 3D view
        ``plane`` (default ``"z=0"``). ``levels`` is a number of evenly spaced levels or a list of
        potentials in volts; ``labels=True`` writes the lines' potentials next to them, leaving out
        values that would overlap a name or another value (near a charge the lines crowd).
        ``width`` and ``opacity`` set the layer's look, values included (see
        :meth:`field_lines`)."""
        look = _layer_style(width, opacity)
        if isinstance(levels, bool) or not (
                (isinstance(levels, int) and levels >= 1)
                or (isinstance(levels, list | tuple) and levels
                    and all(isinstance(v, int | float) for v in levels))):
            raise InvalidInputError(
                "levels must be a number of levels (for example 12) or a list of potentials in "
                f"volts (for example [-10, 0, 10]); got {levels!r}"
            )
        if self.plane is not None:
            if plane is not None and parse_plane(plane, "plane") != self.plane:
                raise InvalidInputError(
                    f"a cross-section draws equipotentials in its own plane ({self.plane}); "
                    "leave out plane=..."
                )
            where = self.plane
        else:
            where = parse_plane("z=0" if plane is None else plane, "plane")
        if labels or not isinstance(levels, int):
            self._check_reference()
        lv = levels if isinstance(levels, int) else tuple(float(v) for v in levels)
        self.layers.append(EquipotentialsSpec(lv, where, bool(labels), *look))
        return self

    # -- removing layers (remove-layers design D1, D2) ---------------------------------------------
    def remove(self, kind: str) -> View:
        """Remove every layer that the method ``kind`` added: ``"field_vectors"``,
        ``"field_lines"``, ``"equipotentials"``, ``"forces"`` or ``"point"``. The other layers
        stay, in their order. For example, to draw the field lines thinner::

            view.remove("field_lines").field_lines(width="thin")

        All layers of the kind go: after ``forces(on=q1)`` and ``forces(on=q2)``,
        ``remove("forces")`` takes both, and ``forces(on=q1)`` adds one back. In the window's
        prompt, ``refresh()`` then redraws the window."""
        spec_class = LAYER_KINDS.get(kind) if isinstance(kind, str) else None
        if spec_class is None:
            raise InvalidInputError(
                f"remove() takes the name of a layer method: {_kind_names()}; got {kind!r}"
            )
        if not any(isinstance(spec, spec_class) for spec in self.layers):
            raise InvalidInputError(f"the view has no {kind} layer; {self._layer_kinds_text()}")
        self.layers = [spec for spec in self.layers if not isinstance(spec, spec_class)]
        return self

    def clear(self) -> View:
        """Remove every layer. The title, camera, text size, alphabet and legend setting stay, and
        the bodies and axes are still drawn."""
        self.layers = []
        return self

    def _layer_kinds_text(self) -> str:
        """What the view has, for error messages: ``its layers are field_lines, forces``."""
        if not self.layers:
            return "it has no layers"
        kinds = [next(k for k, cls in LAYER_KINDS.items() if isinstance(spec, cls))
                 for spec in self.layers]
        return "its layers are " + ", ".join(dict.fromkeys(kinds))

    def _axes(self, region: Region, unit) -> list[Axis]:
        name, factor = unit
        indices = (0, 1, 2) if self.plane is None else self.plane.in_plane
        axes = []
        for i in indices:
            lo, hi = region.lo[i], region.hi[i]
            ticks = nice_ticks(lo / factor, hi / factor)
            tick_labels = [_number(t) for t in ticks]
            axes.append(Axis(i, lo, hi, ticks * factor, tick_labels,
                             rf"{AXES[i]}\ [\mathrm{{{name}}}]"))
        return axes

    def _title_parts(self, unit):
        if self._title is not None:
            return labels.title_parts(self._title)
        if self.plane is None:
            return None
        name, factor = unit
        v = self.plane.value
        value = "0" if v == 0 else rf"{_number(v / factor)}\,\mathrm{{{name}}}"
        return labels.template_parts(style.TEXTS[self.alphabet]["section"],
                                     axis=self.plane.name, value=value)

    def _text(self, key: str, **symbols) -> list[tuple[str, str]]:
        return labels.template_parts(style.TEXTS[self.alphabet][key], **symbols)

    # -- output -----------------------------------------------------------------------------------
    def scene_class(self):
        """A Manim scene class that draws this view exactly as :meth:`render` does. Subclass it,
        call ``super().construct()``, and add your own animations after the view's."""
        if online.connected():
            raise online.files_need_a_computer("view.scene_class()")
        from fieldlab.viz.scene import build_scene_class

        return build_scene_class(self)

    def show(self, open: bool = True) -> Path | None:
        """Render a quick low-quality still image and return its path. In Jupyter it is shown
        below the cell; in a script it opens in the default image viewer (``open=False`` only
        writes the file). Images go to ``media/`` in the current directory. On the web page
        FieldLab online it shows the view there, like :meth:`window`, and returns None."""
        if online.connected():
            return online.send(self)
        path = self._render_file(Path("media") / "fieldlab_preview.png", "low", animate=False)
        if _in_jupyter():
            _display(path)
        elif open:
            from manim.utils.file_ops import open_file

            open_file(path)
        return path

    def window(self, prompt: bool | None = None) -> None:
        """Open the view in a window that you can turn, move and zoom with the mouse, and
        return when it is closed.

        3D: left-drag turns the camera, middle- or right-drag moves the scene, scroll zooms.
        Cross-section: drag moves the plane, scroll zooms about the mouse. ``r`` goes back to
        the starting view and ``q`` closes the window. Run from a terminal (VS Code's Run
        button included), a Python prompt opens next to the window (it needs IPython) with your
        variables and ``view``; ``refresh()`` there redraws the window and ``exit()`` closes it.
        In Jupyter only the window opens. ``prompt=True`` or ``False`` overrides that choice.
        Raises :class:`~fieldlab.errors.DisplayError` when no window can be opened.
        On the web page FieldLab online the view appears on the page, without a prompt.
        """
        if online.connected():
            return online.send(self)
        from fieldlab.viz.window import run

        caller = sys._getframe(1)
        namespace = {**caller.f_globals, **caller.f_locals}
        del caller
        run(self, prompt, namespace)

    def render(self, path, quality: str = "medium") -> Path:
        """Write the view to ``path`` (``.mp4`` or ``.gif``: an animation in which the bodies
        and then each layer appear, followed in 3D by a camera orbit; ``.png``: a still image of
        the finished scene; ``.svg``: the same still image as vectors, which scales without blur
        in a document and can be retouched in a vector editor; its letters are outlines).
        ``quality`` is ``"low"``, ``"medium"`` or ``"high"`` (for ``.svg`` only the nominal size
        in pixels). Returns the absolute path; an existing file is overwritten. For an exam or a
        handout, draw on white: ``s.view(theme="print")``; its ``.svg`` has no background, so the
        page shows through."""
        if online.connected():
            raise online.files_need_a_computer("view.render()")
        target = Path(path)
        suffix = target.suffix.lower()
        if suffix not in FORMATS:
            raise InvalidInputError(
                f"render() writes {', '.join(FORMATS)} files; got {str(path)!r}"
            )
        if quality not in QUALITIES:
            raise InvalidInputError(
                f'quality must be "low", "medium" or "high"; got {quality!r}'
            )
        out = self._render_file(target, quality, animate=suffix not in STILLS)
        if _in_jupyter():
            _display(out)
        return out

    def _render_file(self, target: Path, quality: str, *, animate: bool) -> Path:
        m = require_manim()
        target = target.resolve()
        fmt = FORMATS[target.suffix.lower()]
        svg = target.suffix.lower() == ".svg"
        scene_cls = self.scene_class()
        scene_cls.animate_layers = animate
        with render_folder() as tmp:
            options = {
                "quality": QUALITIES[quality], "format": fmt, "media_dir": str(tmp),
                "output_file": "fieldlab", "disable_caching": True, "verbosity": "WARNING",
                "progress_bar": "none", "write_to_movie": fmt != "png",
                "save_last_frame": fmt == "png",
            }
            with m.tempconfig(options):
                scene = scene_cls()
                scene.render()
                target.parent.mkdir(parents=True, exist_ok=True)
                if svg:
                    from fieldlab.viz.svg import write_svg

                    # print: no background, the page is the paper (and no white box to
                    # click on in an editor); screen: its black, without which its light
                    # lines would vanish on a white page
                    paper = self._theme == "print"
                    return write_svg(scene, target,
                                     None if paper else style.THEMES[self._theme].background)
                produced = _produced_file(scene, tmp, fmt)
            shutil.copyfile(produced, target)
        return target


# -- helpers --------------------------------------------------------------------------------------
@dataclass
class _Context:
    sampler: FieldSampler
    region: Region
    bodies: list
    q_max: float | None


def _kind_names() -> str:
    names = [f'"{k}"' for k in LAYER_KINDS]
    return ", ".join(names[:-1]) + " or " + names[-1]


def _check_switch(name: str, value) -> bool:
    """An on/off option (``axes``, ``legend``, ``labels``, ``show_title``): only ``True`` or
    ``False``."""
    if not isinstance(value, bool):
        raise InvalidInputError(f"{name} must be True or False; got {value!r}")
    return value


def _layer_style(width, opacity) -> tuple[float, float]:
    """A layer's checked ``(width factor, opacity)`` (design D4)."""
    return style.width_scale(width), style.check_opacity(opacity)


def _number(value: float) -> str:
    text = f"{value:.4g}"
    if "e" in text:
        mant, exp = text.split("e")
        text = rf"{mant}\cdot 10^{{{int(exp)}}}"
    return text.replace(".", "{,}")


def _produced_file(scene, tmp: Path, fmt: str) -> Path:
    writer = scene.renderer.file_writer
    if fmt == "png":
        path = getattr(writer, "image_file_path", None)
    elif fmt == "gif":
        path = getattr(writer, "gif_file_path", None) or getattr(writer, "movie_file_path", None)
    else:
        path = getattr(writer, "movie_file_path", None)
    if path is not None and Path(path).exists():
        return Path(path)
    found = sorted(tmp.rglob(f"*.{fmt}"), key=lambda p: p.stat().st_mtime)
    if not found:
        raise RuntimeError(
            f"Manim did not write a .{fmt} file; run `python -m fieldlab.doctor --viz` to check "
            "LaTeX"
        )
    return found[-1]


def _in_jupyter() -> bool:
    """True inside a Jupyter kernel (IPython is only looked at if it is already loaded)."""
    ipython = sys.modules.get("IPython")
    if ipython is None:
        return False
    try:
        shell = ipython.get_ipython()
    except Exception:  # pragma: no cover - unusual frontends
        return False
    return shell is not None and hasattr(shell, "kernel")


def _display(path: Path) -> None:
    from IPython.display import SVG, Image, Video, display

    if path.suffix.lower() == ".mp4":
        display(Video(str(path), embed=True))
    elif path.suffix.lower() == ".svg":
        display(SVG(filename=str(path)))
    else:
        display(Image(filename=str(path)))
