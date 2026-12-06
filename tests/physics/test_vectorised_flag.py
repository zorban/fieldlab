"""The internal `vectorised` flag used by drawing (first-visuals D4) and Strip.line_elements."""

import time

import numpy as np
import pytest

from fieldlab import (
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
    cos,
)
from fieldlab.coords import phi, r, theta, x
from fieldlab.units import deg

Q0 = 1e-9

CASES = [
    (PointCharge(Q0, at=(0.1, 0, 0)), True),
    (InfiniteLine(Q0, through=(0.1, 0, 0)), True),
    (LineSegment((0, 0, 0), (0.2, 0, 0), Q=Q0), True),
    (LineSegment((0, 0, 0), (0.2, 0, 0), Q_prime=Q0 * x), False),
    (Ring(0.1, Q=Q0), True),
    (Ring(0.1, Q_prime=Q0 * cos(phi)), False),
    (Arc(0.1, (0, 180 * deg), Q=Q0), False),
    (Arc(0.1, (0, 360 * deg), Q=Q0), True),
    (Disc(0.1, Q=Q0), False),
    (Disc(0.1, rho_s=Q0 * r), False),
    (Strip(Q0, x=(-0.1, 0.1), y=0), True),
    (Strip(Q0 * x, x=(-0.1, 0.1), y=0), False),
    (SphereSurface(0.1, Q=Q0), True),
    (SphereSurface(0.1, rho_s=Q0 * cos(theta)), False),
    (Ball(0.1, Q=Q0), True),
    (Ball(0.1, rho=Q0 * r), False),
]


@pytest.mark.parametrize("source,expected", CASES, ids=lambda c: repr(c))
def test_flag(source, expected):
    assert source.vectorised is expected


@pytest.mark.parametrize("source", [c for c, v in CASES if v], ids=repr)
def test_vectorised_sources_are_fast(source):
    P = np.random.default_rng(1).uniform(-1, 1, (10_000, 3)) + np.array([0, 0, 2.0])
    t = time.perf_counter()
    source.E_num(P, 8.854e-12)
    source.V_num(P, 8.854e-12)
    assert time.perf_counter() - t < 0.5


@pytest.mark.parametrize("density", [Q0, Q0 * (1 + 20 * x)], ids=["uniform", "x"])
def test_strip_line_elements_reproduce_the_strip(density):
    strip = Strip(density, x=(-0.1, 0.1), y=0.02)
    pts, direction, q_prime = strip.line_elements(64)
    assert np.allclose(direction, (0, 0, 1))
    lines = [InfiniteLine(q, through=p, direction=direction)
             for p, q in zip(pts, q_prime, strict=True)]
    rng = np.random.default_rng(7)
    P = rng.uniform(-0.3, 0.3, (300, 3))
    P = P[strip.distance(P) > 0.05 * 0.2]
    eps = 8.854e-12
    E_lines = sum(line.E_num(P, eps) for line in lines)
    E_strip = strip.E_num(P, eps)
    scale = np.linalg.norm(E_strip, axis=1)
    assert np.all(np.linalg.norm(E_lines - E_strip, axis=1) <= 1e-6 * scale)

    s_strip, s_lines = System(), System()
    s_strip.add(strip)
    for line in lines:
        s_lines.add(line)
    for A, B in zip(P[:20], P[20:40], strict=True):
        U = float(s_strip.voltage(tuple(A), tuple(B)))
        assert float(s_lines.voltage(tuple(A), tuple(B))) == pytest.approx(U, rel=1e-6, abs=1e-9)
