"""InfiniteLine (charge-sources spec: Infinite line, Potential of infinite sources)."""

import math

import numpy as np
import pytest

from fieldlab.errors import InvalidInputError, SingularPointError
from fieldlab.physics.electrostatics.sources.line import InfiniteLine
from fieldlab.symbolic import Param
from tests import reference as ref
from tests.physics import helpers

EPS0 = helpers.EPS0
QP = 3e-9


def test_field_of_a_line_along_z():
    line = InfiniteLine(QP)
    E = line.E_num(np.array([[0, 2.0, 5.0]]), EPS0)[0]
    assert E == pytest.approx([0, QP / (4 * math.pi * EPS0 * 1.0), 0], rel=1e-12)


def test_potential_relative_to_a_reference():
    line = InfiniteLine(QP)
    r, r0 = 0.3, 1.7
    V = line.V_num(np.array([[r, 0, 0], [0, r0, 0]]), EPS0)
    assert V[0] - V[1] == pytest.approx(QP / (2 * math.pi * EPS0) * math.log(r0 / r), rel=1e-12)


def test_reference_and_gradient_for_an_oblique_line():
    line = InfiniteLine(QP, through=(0.1, -0.2, 0.05), direction=(1, 2, -1))
    ref_point = np.array([0.4, 0.4, 0.4])
    pts = helpers.random_points(6, 0.5, seed=7, keep=lambda p: line.distance(p[None])[0] > 0.01)
    helpers.check_reference(
        line,
        lambda p: ref.infinite_line(QP, line.through.num, line.direction.num, p, ref_point),
        pts, ref_point=ref_point, rtol=1e-6,
    )
    helpers.check_gradient(line, pts, h=1e-7)


def test_singular_on_the_line():
    line = InfiniteLine(QP, direction=(0, 1, 0))
    with pytest.raises(SingularPointError):
        line.check_points(np.array([[0, 123.0, 0]]), "E")


def test_inputs():
    with pytest.raises(InvalidInputError, match="InfiniteLine takes Q_prime"):
        InfiniteLine(Q=1e-9)
    with pytest.raises(InvalidInputError, match="only a uniform charge"):
        InfiniteLine(lambda s: s)
    with pytest.raises(InvalidInputError, match="non-zero"):
        InfiniteLine(QP, direction=(0, 0, 0))


def test_formula():
    q, h = Param("Q_prime", QP), Param("h", 0.2)
    line = InfiniteLine(q, through=(0, -h, 0), direction=(1, 0, 0))
    helpers.check_formula(line, (0.5, 0.1, 0.3))
