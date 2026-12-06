"""Shared systems for the drawing-geometry tests."""

import numpy as np

from fieldlab import PointCharge, System
from fieldlab.units import m, pC
from fieldlab.viz import shapes
from fieldlab.viz.region import auto_region
from fieldlab.viz.sampling import FieldSampler

A = 0.2 * m


def problem_4():
    s = System()
    s.add(PointCharge(20 * pC, at=(-A, 0, 0), name="Q1"))
    s.add(PointCharge(20 * pC, at=(A, 0, 0), name="Q2"))
    q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * A, 0), name="Q3"))
    return s, q3


def sampler_for(system, region=None):
    region = region or auto_region(shapes.extent_points(system.sources))
    return FieldSampler(system, region), region


def angle_deg(u, v):
    u = u / np.linalg.norm(u, axis=-1, keepdims=True)
    v = v / np.linalg.norm(v, axis=-1, keepdims=True)
    return np.degrees(np.arccos(np.clip(np.sum(u * v, axis=-1), -1, 1)))
