"""Charge elements of finite bodies (task 5.5; design D9)."""

import math

import numpy as np
import pytest

from fieldlab.physics.electrostatics.sources.arc import Arc
from fieldlab.physics.electrostatics.sources.ball import Ball
from fieldlab.physics.electrostatics.sources.disc import Disc
from fieldlab.physics.electrostatics.sources.ring import Ring
from fieldlab.physics.electrostatics.sources.segment import LineSegment
from fieldlab.physics.electrostatics.sources.sphere import SphereSurface
from tests import reference as ref
from tests.physics import helpers

EPS0 = helpers.EPS0
QP, P0 = 4e-9, np.array([0.03, -0.04, 0.05])  # a point charge near each body

BODIES = {
    "segment": (
        LineSegment((-0.05, 0, 0.01), (0.04, 0.02, -0.01), Q_prime=2e-9),
        lambda b, p: ref.segment(b.start.num, b.end.num, ref.uniform(2e-9), p),
    ),
    "ring": (
        Ring(0.05, Q_prime=2e-9, normal=(0, 1, 1)),
        lambda b, p: ref.ring(0.05, ref.uniform(2e-9), p, normal=(0, 1, 1)),
    ),
    "arc": (
        Arc(0.05, angles=(0.3, 2.5), Q_prime=2e-9),
        lambda b, p: ref.arc(0.05, 0.3, 2.5, ref.uniform(2e-9), p),
    ),
    "disc": (
        Disc(0.05, rho_s=2e-9, normal=(1, 0, 0)),
        lambda b, p: ref.disc(0.05, ref.uniform(2e-9), p, normal=(1, 0, 0)),
    ),
    "sphere": (
        SphereSurface(0.03, rho_s=2e-9, center=(0.0, 0.01, 0.0)),
        lambda b, p: ref.sphere_surface(0.03, ref.uniform(2e-9), p, center=(0.0, 0.01, 0.0)),
    ),
    # Outside a uniform ball the field is that of a point charge (independent of fieldlab).
    "ball": (
        Ball(0.03, Q=5e-9, center=(0.0, 0.0, -0.01)),
        lambda b, p: ref.point(5e-9, (0.0, 0.0, -0.01), p),
    ),
}


@pytest.mark.parametrize("name", BODIES)
def test_elements_sum_to_the_total_charge(name):
    body, _ = BODIES[name]
    _, dq = body.charge_elements(32)
    assert dq.sum() == pytest.approx(float(body.total_charge()), rel=1e-12)


@pytest.mark.parametrize("name", BODIES)
def test_force_from_a_point_charge_matches_the_reference(name):
    """Σ dq·E_point(node) is the force on the body; by Newton's third law it equals
    −Q·E_body(P0), which the reference integrates independently."""
    body, reference = BODIES[name]
    k = 1 / (4 * math.pi * EPS0)

    def E_point(nodes):
        d = nodes - P0
        return k * QP * d / np.linalg.norm(d, axis=1)[:, None] ** 3

    force = body.integrate_charge(E_point)
    E_body, _ = reference(body, P0)
    assert helpers.rel_err(force, -QP * E_body) < 1e-6
