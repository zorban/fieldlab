"""Metres → scene units, shared by the Manim scene and the drawing on a web page. Nothing here
imports manim."""

from __future__ import annotations

import numpy as np

from fieldlab.viz import shapes as sh
from fieldlab.viz import style


class Mapper:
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


def on_a_body(bodies, to_scene: Mapper, q, clearance=style.BODY_CLEARANCE) -> bool:
    """Whether scene point ``q`` lies on (or right next to) a compact body."""
    for shape in bodies:
        for p in shape.primitives:
            if isinstance(p, sh.Dot):
                center, radius = p.position, p.radius
            elif isinstance(p, sh.SolidBall | sh.FilledDisc):
                center, radius = p.center, p.radius
            else:
                continue
            if np.linalg.norm(to_scene.one(center) - q) < to_scene.length(radius) + clearance:
                return True
    return False
