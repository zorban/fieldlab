"""Point handling, vectors, local frames and the angle convention.

Angle convention (rings, arcs, discs, sphere surfaces): ``phi`` lies in the plane perpendicular to
the normal (axis), is measured from ``zero_direction`` and increases counter-clockwise seen from
the tip of the normal. The default zero direction is the projection of the x axis onto that plane,
or of the y axis when the normal is parallel to the x axis.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import sympy

from fieldlab.errors import InvalidInputError
from fieldlab.symbolic import Input, ParamSymbol, as_point, merge_params

PARALLEL_TOL = 1e-12


def points_array(points) -> tuple[np.ndarray, bool]:
    """Numeric points as an (N, 3) float array, and whether a single point was given."""
    arr = np.asarray(points, dtype=float)
    if arr.shape == (3,):
        return arr.reshape(1, 3), True
    if arr.ndim == 2 and arr.shape[1] == 3:
        return arr, False
    raise InvalidInputError(f"points must be (x, y, z) or an N×3 array; got shape {arr.shape}")


@dataclass
class Vector:
    """A 3-vector input: numbers plus its formula form."""

    num: np.ndarray
    sym: sympy.Matrix
    params: dict[ParamSymbol, float] = field(default_factory=dict)

    @property
    def symbolic(self) -> bool:
        return any(isinstance(s, ParamSymbol) for s in self.sym.free_symbols)


def as_vector(v, what: str) -> Vector:
    """A position or direction given as three numbers/Params (no free variables)."""
    coords: list[Input] = as_point(v, what)
    return Vector(
        np.array([c.value for c in coords], dtype=float),
        sympy.Matrix([c.expr for c in coords]),
        merge_params(*(c.params for c in coords)),
    )


def unit_vector(v: Vector, what: str) -> Vector:
    """Normalise a direction; a zero vector is an error naming ``what``."""
    norm = float(np.linalg.norm(v.num))
    if norm == 0 or not np.isfinite(norm):
        raise InvalidInputError(f"{what} must be a non-zero vector; got {tuple(v.num)}")
    sym_norm = sympy.sqrt(sum(c**2 for c in v.sym))
    sym = (v.sym / sym_norm).applyfunc(sympy.simplify) if v.symbolic else v.sym / sym_norm
    return Vector(v.num / norm, sym, v.params)


@dataclass
class Frame:
    """Orthonormal frame (e0, e90, n): e0 is phi = 0, e90 is phi = 90°, n the normal/axis."""

    e0: np.ndarray
    e90: np.ndarray
    n: np.ndarray
    e0_s: sympy.Matrix
    e90_s: sympy.Matrix
    n_s: sympy.Matrix

    def matrix(self) -> np.ndarray:
        """Rows e0, e90, n: local coordinates = M @ (P - centre)."""
        return np.vstack([self.e0, self.e90, self.n])

    def point_at(self, center: np.ndarray, radius: float, phi: float) -> np.ndarray:
        return center + radius * (np.cos(phi) * self.e0 + np.sin(phi) * self.e90)


def angle_frame(normal, zero_direction=None, *, normal_name: str = "normal") -> Frame:
    """The (e0, e90, n) frame for the angle convention described in this module."""
    n = unit_vector(as_vector(normal, normal_name), normal_name)
    if zero_direction is None:
        base_axis = (1, 0, 0)
        if np.linalg.norm(np.cross(n.num, [1.0, 0.0, 0.0])) < PARALLEL_TOL:
            base_axis = (0, 1, 0)
        base = as_vector(base_axis, "zero_direction")
    else:
        base = as_vector(zero_direction, "zero_direction")
        if np.linalg.norm(base.num) == 0:
            raise InvalidInputError("zero_direction must be a non-zero vector")
        if np.linalg.norm(np.cross(n.num, base.num / np.linalg.norm(base.num))) < 1e-9:
            raise InvalidInputError(
                f"zero_direction {tuple(base.num)} is parallel to the {normal_name}; it must "
                f"point along the plane of the body (perpendicular to the {normal_name})"
            )
    proj = base.num - np.dot(base.num, n.num) * n.num
    e0 = proj / np.linalg.norm(proj)
    proj_s = base.sym - (base.sym.dot(n.sym)) * n.sym
    e0_s = (proj_s / sympy.sqrt(proj_s.dot(proj_s))).applyfunc(sympy.simplify)
    e90 = np.cross(n.num, e0)
    e90_s = n.sym.cross(e0_s).applyfunc(sympy.simplify)
    return Frame(e0, e90, n.num, e0_s, e90_s, n.sym)


def direction_frame(direction, what: str = "direction") -> Frame:
    """A frame whose ``n`` is ``direction`` (for lines and segments)."""
    return angle_frame(direction, normal_name=what)
