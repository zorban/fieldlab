"""Force arrows and their components (design D8).

Forces come from ``System.force_on`` (exact). All arrows of one layer share a scale: the largest
force is drawn with a length of 25% of the region's largest side.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from fieldlab.physics.electrostatics.sources import PointCharge
from fieldlab.viz import labels, shapes, style

#: A force is drawn as zero when it is below this fraction of the sum of the separate forces.
ZERO = 1e-9
#: Components smaller than this fraction of the force are left out.
MIN_COMPONENT = 1e-3


@dataclass
class ForceArrow:
    name: str
    name_tex: str
    start: np.ndarray            # [m]
    force: np.ndarray            # [N]
    vector: np.ndarray           # drawn arrow [m]
    components: list[tuple[int, np.ndarray]] = field(default_factory=list)  # (axis, vector [m])
    zero: bool = False


@dataclass
class ForcesLayer:
    arrows: list[ForceArrow] = field(default_factory=list)
    kind: str = "forces"


def _separate_forces_sum(system, source) -> float:
    """Σ_k |F_k|: the size of the force from each other source alone."""
    others = [s for s in system.sources if s is not source]
    eps = system.medium.eps
    if isinstance(source, PointCharge):
        P = source.at.num.reshape(1, 3)
        return float(sum(abs(source.Q) * np.linalg.norm(s.E_num(P, eps)[0]) for s in others))
    from fieldlab.physics.electrostatics.system import System

    total = 0.0
    for other in others:
        pair = System()
        pair.medium = system.medium
        pair.add(source)
        pair.add(other)
        total += float(np.linalg.norm(pair.force_on(source).value))
    return total


def force_arrows(system, sources, region, *, components: bool = False, plane=None) -> ForcesLayer:
    layer = ForcesLayer()
    forces, starts = [], []
    for src in sources:
        forces.append(np.asarray(system.force_on(src).value, dtype=float))
        starts.append(shapes.charge_center(src))
    if plane is not None:
        forces_drawn = [plane.in_plane_part(f.reshape(1, 3))[0] for f in forces]
        starts = [plane.project(p.reshape(1, 3))[0] for p in starts]
    else:
        forces_drawn = forces
    sizes = [np.linalg.norm(f) for f in forces]
    zero = [size <= ZERO * _separate_forces_sum(system, src) if size > 0 else True
            for src, size in zip(sources, sizes, strict=True)]
    drawn = [np.linalg.norm(f) for f, z in zip(forces_drawn, zero, strict=True) if not z]
    f_max = max(drawn, default=0.0)
    scale = style.FORCE_LENGTH * region.size / f_max if f_max > 0 else 0.0
    axes = (0, 1, 2) if plane is None else plane.in_plane
    for src, F, Fd, start, is_zero in zip(sources, forces, forces_drawn, starts, zero,
                                          strict=True):
        name = system.name_of(src)
        arrow = ForceArrow(name, labels.to_tex(name), start, F, Fd * scale, zero=is_zero)
        if not is_zero and components:
            mag = np.linalg.norm(F)
            for k in axes:
                if abs(F[k]) >= MIN_COMPONENT * mag:
                    c = np.zeros(3)
                    c[k] = Fd[k] * scale
                    arrow.components.append((k, c))
        if is_zero:
            arrow.vector = np.zeros(3)
        layer.arrows.append(arrow)
    return layer
