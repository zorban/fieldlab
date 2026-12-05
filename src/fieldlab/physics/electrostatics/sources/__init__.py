"""Charge sources: point charge, line charges, surface charges and the ball."""

from fieldlab.physics.electrostatics.sources.arc import Arc
from fieldlab.physics.electrostatics.sources.ball import Ball
from fieldlab.physics.electrostatics.sources.base import Source
from fieldlab.physics.electrostatics.sources.disc import Disc
from fieldlab.physics.electrostatics.sources.line import InfiniteLine
from fieldlab.physics.electrostatics.sources.point import PointCharge
from fieldlab.physics.electrostatics.sources.ring import Ring
from fieldlab.physics.electrostatics.sources.segment import LineSegment
from fieldlab.physics.electrostatics.sources.sphere import SphereSurface
from fieldlab.physics.electrostatics.sources.strip import Strip

__all__ = [
    "Arc", "Ball", "Disc", "InfiniteLine", "LineSegment", "PointCharge", "Ring", "Source",
    "SphereSurface", "Strip",
]
