"""FieldLab: an electrostatics construction kit for OET1 students.

Describe an exam problem in code (charges, charged bodies, the medium), then ask for
E, V, U and forces. Results carry a number, a unit and, where a closed form exists, a formula.

Example (book problem 4, chapter 1)::

    from fieldlab import PointCharge, System
    from fieldlab.units import m, pC

    a = 0.2 * m
    s = System(medium="air")
    s.add(PointCharge(20 * pC, at=(-a, 0, 0), name="Q1"))
    s.add(PointCharge(20 * pC, at=(a, 0, 0), name="Q2"))
    q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * a, 0), name="Q3"))
    print(s.force_on(q3))            # F = (0, -8.04e-11, 0) N

Units are in :mod:`fieldlab.units`; coordinate symbols for densities given as functions are in
:mod:`fieldlab.coords`. Rendering (Manim) lives in :mod:`fieldlab.viz` and is never imported here.
"""

from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _version

from fieldlab.errors import (
    DisplayError,
    FieldLabError,
    FieldLabWarning,
    InvalidInputError,
    NotSupportedError,
    ReferenceRequiredError,
    SingularPointError,
)
from fieldlab.physics.electrostatics import (
    Arc,
    Ball,
    Disc,
    InfiniteLine,
    LineSegment,
    PointCharge,
    Ring,
    SphereSurface,
    Strip,
    System,
)
from fieldlab.results import ScalarResult, VectorResult
from fieldlab.symbolic import Param, Var, atan, cos, exp, log, pi, sin, sqrt, tan

try:
    __version__ = _version("fieldlab")
except PackageNotFoundError:  # pragma: no cover - running from a source tree without install
    __version__ = "unknown"

__all__ = [
    "Arc",
    "Ball",
    "Disc",
    "DisplayError",
    "FieldLabError",
    "FieldLabWarning",
    "InfiniteLine",
    "InvalidInputError",
    "LineSegment",
    "NotSupportedError",
    "Param",
    "PointCharge",
    "ReferenceRequiredError",
    "Ring",
    "ScalarResult",
    "SingularPointError",
    "SphereSurface",
    "Strip",
    "System",
    "Var",
    "VectorResult",
    "atan",
    "cos",
    "exp",
    "log",
    "pi",
    "sin",
    "sqrt",
    "tan",
]
