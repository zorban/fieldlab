"""The drawing sampler agrees with System.E / System.V within 1e-3 (visual-layers spec;
design D4)."""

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
from fieldlab.viz.region import explicit_region
from fieldlab.viz.sampling import FieldSampler

Q0 = 1e-9
A = 0.1
REGION = explicit_region(((-0.3, 0.3), (-0.3, 0.3), (-0.3, 0.3)))

CASES = {
    "point": lambda: PointCharge(Q0, at=(0.05, 0.02, 0)),
    "line": lambda: InfiniteLine(Q0, through=(0.02, 0, 0)),
    "segment": lambda: LineSegment((-A, 0, 0), (A, 0.05, 0), Q=Q0),
    "segment Q0*x/a": lambda: LineSegment((-A, 0, 0), (A, 0, 0), Q_prime=Q0 * x / A),
    "ring": lambda: Ring(A, Q=Q0, normal=(1, 1, 0)),
    "ring cos phi": lambda: Ring(A, Q_prime=Q0 * cos(phi)),
    "arc": lambda: Arc(A, (0, 180 * deg), Q=Q0),
    "arc cos phi": lambda: Arc(A, (0, 270 * deg), Q_prime=Q0 * (1 + cos(phi))),
    "disc": lambda: Disc(A, Q=Q0, normal=(0, 1, 1)),
    "disc rho(r)": lambda: Disc(A, rho_s=Q0 * r / A),
    "strip": lambda: Strip(Q0, x=(-A, A), y=-0.05),
    "strip rho(x)": lambda: Strip(Q0 * (1 + x / A), x=(-A, A), y=-0.05),
    "sphere": lambda: SphereSurface(A, Q=Q0),
    "sphere cos theta": lambda: SphereSurface(A, rho_s=Q0 * cos(theta)),
    "ball": lambda: Ball(A, Q=Q0),
    "ball rho(r)": lambda: Ball(A, rho=Q0 * r / A),
    "ball callable": lambda: Ball(A, rho=lambda r: 1e-9 * (1 + 30 * r**2)),
}


def _points(sampler, n=200, seed=3):
    rng = np.random.default_rng(seed)
    P = rng.uniform(REGION.lo, REGION.hi, (6 * n, 3))
    keep = np.all(sampler.distances(P) > sampler.d_min, axis=0)
    # inside a ball the field is defined: keep those points too (distance 0 there)
    for s in sampler.sources:
        if isinstance(s, Ball):
            rr = np.linalg.norm(P - s.center.num, axis=1)
            keep |= rr < s.a - sampler.d_min
    return P[keep][:n]


@pytest.mark.parametrize("make", list(CASES.values()), ids=list(CASES))
def test_sampler_matches_system(make):
    source = make()
    s = System(reference=(0.29, 0.29, 0.29))
    s.add(source)
    sampler = FieldSampler(s, REGION)
    P = _points(sampler)
    assert len(P) == 200

    E, E_exact = sampler.E(P), s.E(P)
    mag = np.linalg.norm(E_exact, axis=1)
    assert np.all(np.linalg.norm(E - E_exact, axis=1) <= 1e-3 * mag + 1e-9 * np.median(mag))

    V, V_exact = sampler.V_referenced(P), s.V(P)
    assert np.all(np.abs(V - V_exact) <= 1e-3 * np.abs(V_exact) + 1e-5 * np.max(np.abs(V_exact)))


def test_reference_required_for_referenced_potential():
    from fieldlab import ReferenceRequiredError

    s = System()
    s.add(InfiniteLine(Q0))
    sampler = FieldSampler(s, REGION)
    sampler.V(np.array([[0.1, 0, 0]]))                 # raw gauge is fine
    with pytest.raises(ReferenceRequiredError):
        sampler.V_referenced(np.array([[0.1, 0, 0]]))


def test_distances_and_ball_interior():
    s = System()
    s.add(Ball(A, Q=Q0))
    s.add(LineSegment((-A, 0.2, 0), (A, 0.2, 0), Q=Q0))
    sampler = FieldSampler(s, REGION)
    P = np.array([[0, 0, 0], [0, 0.2, 0], [0, 0.15, 0]])
    assert np.allclose(sampler.body_distance(P), [0, 0, 0.05])
    # the ball is not singular for E: the centre is far from every singular body
    assert sampler.singular_distance(P)[0] == pytest.approx(0.2)


@pytest.mark.slow
@pytest.mark.parametrize("make", [
    lambda: LineSegment((-A, 0, 0), (A, 0, 0), Q_prime=Q0 * x / A),
    lambda: Disc(A, Q=Q0, normal=(0, 1, 1)),
], ids=["segment Q0*x/a", "disc"])
def test_sampler_is_fast(make):
    s = System()
    s.add(make())
    sampler = FieldSampler(s, REGION)
    P = _points(sampler, n=10_000, seed=5)
    t = time.perf_counter()
    sampler.E(P)
    sampler.V(P)
    assert time.perf_counter() - t < 5.0
