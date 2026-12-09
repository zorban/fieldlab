"""SVG output: the finished scene drawn again, as vectors (svg-and-print-theme design D1).

Manim's Cairo camera draws every VMobject through one ``cairo.Context`` on its pixel array. Here
the same camera draws the same mobjects through a context on a ``cairo.SVGSurface`` instead, so
the SVG is the PNG's picture made of paths: same projection (3D), same drawing order (z-index),
same strokes, fills and gradients. Manim swaps red and blue when it hands colours to Cairo,
because its pixel array is RGBA and Cairo's ARGB32 surface stores BGRA; an SVG surface takes
colours as they are, so the swap is undone here.
"""

from __future__ import annotations

import itertools as it
from pathlib import Path

import cairo
import numpy as np


class _SvgDrawing:
    """Mixed into the scene's camera class while it draws onto ``self.fieldlab_svg_context``."""

    fieldlab_svg_context: cairo.Context

    def get_cairo_context(self, pixel_array):
        return self.fieldlab_svg_context

    def set_cairo_context_color(self, ctx, rgbas, vmobject):
        if len(rgbas) == 1:
            ctx.set_source_rgba(*rgbas[0])
        else:
            points = self.transform_points_pre_display(
                vmobject, vmobject.get_gradient_start_and_end_points())
            pattern = cairo.LinearGradient(*it.chain(*(point[:2] for point in points)))
            for rgba, offset in zip(rgbas, np.linspace(0, 1, len(rgbas)), strict=True):
                pattern.add_color_stop_rgba(offset, *rgba)
            ctx.set_source(pattern)
        return self


def _frame_matrix(camera) -> cairo.Matrix:
    """Scene units → pixels, as ``Camera.get_cairo_context`` sets it."""
    pw, ph = camera.pixel_width, camera.pixel_height
    fw, fh = camera.frame_width, camera.frame_height
    fc = camera.frame_center
    return cairo.Matrix(pw / fw, 0, 0, -(ph / fh), pw / 2 - fc[0] * pw / fw,
                        ph / 2 + fc[1] * ph / fh)


def write_svg(scene, path: Path, background: str | None) -> Path:
    """Write the mobjects of a rendered Cairo ``scene`` to ``path`` as an SVG of the camera's
    pixel size, on a ``background`` (``"#RRGGBB"``) rectangle, or transparent when it is None."""
    camera = scene.renderer.camera
    path = Path(path)
    surface = cairo.SVGSurface(str(path), camera.pixel_width, camera.pixel_height)
    try:
        ctx = cairo.Context(surface)
        if background is not None:
            h = background.lstrip("#")
            ctx.set_source_rgb(*(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)))
            ctx.paint()
        ctx.set_matrix(_frame_matrix(camera))

        original = type(camera)
        camera.__class__ = type("SvgCamera", (_SvgDrawing, original), {})
        camera.fieldlab_svg_context = ctx
        try:
            camera.capture_mobjects(scene.mobjects)
        finally:
            camera.__class__ = original
            del camera.fieldlab_svg_context
            camera.reset()
    finally:
        surface.finish()
    return path
