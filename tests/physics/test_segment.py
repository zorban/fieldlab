"""LineSegment (charge-sources spec: Line segment)."""

import math

import numpy as np
import pytest
import sympy

from fieldlab.errors import InvalidInputError, SingularPointError
from fieldlab.physics.electrostatics.sources.segment import LineSegment
from fieldlab.symbolic import EPS0 as EPS0_SYM
from fieldlab.symbolic import Param, Var
from tests import reference as ref
from tests.physics import helpers

EPS0 = helpers.EPS0
L, QP = 0.1, 2e-9


def test_perpendicular_bisector():
    seg = LineSegment((-L, 0, 0), (L, 0, 0), Q_prime=QP)
    d = 0.05
    E = seg.E_num(np.array([[0, d, 0]]), EPS0)[0]
    expected = QP * L / (2 * math.pi * EPS0 * d * math.hypot(L, d))
    assert E == pytest.approx([0, expected, 0], rel=1e-9, abs=1e-9 * expected)


def test_extension_of_the_segment():
    seg = LineSegment((-L, 0, 0), (L, 0, 0), Q_prime=QP)
    E = seg.E_num(np.array([[2 * L, 0, 0]]), EPS0)[0]
    expected = QP / (4 * math.pi * EPS0) * (1 / L - 1 / (3 * L))
    assert E == pytest.approx([expected, 0, 0], rel=1e-12, abs=1e-12 * expected)


def _segment_ref(seg, qp):
    return lambda p: ref.segment(seg.start.num, seg.end.num, ref.uniform(qp), p)


def test_reference_at_random_points():
    seg = LineSegment((0.02, -0.03, 0.01), (-0.05, 0.04, 0.06), Q_prime=QP)
    pts = helpers.random_points(10, 0.12, seed=5,
                                keep=lambda p: seg.distance(p[None])[0] > 1e-3 * seg.length)
    helpers.check_reference(seg, _segment_ref(seg, QP), pts)
    helpers.check_gradient(seg, pts, h=1e-7)


@pytest.mark.parametrize("offset", [1e-3, 1e-5, 1e-8])
@pytest.mark.parametrize("along", [-0.05, 0.15])
def test_close_to_the_extension_line(offset, along):
    """Points just off the line through the segment, beyond either end (cancellation-prone)."""
    seg = LineSegment((0, 0, 0), (L, 0, 0), Q_prime=QP)
    p = np.array([along, offset, 0.0])
    helpers.check_reference(seg, _segment_ref(seg, QP), [p])
    on_line = seg.E_num(np.array([[along, 0, 0]]), EPS0)[0]
    assert on_line[1] == 0 and on_line[2] == 0


def test_total_charge_and_Q_input():
    seg = LineSegment((0, 0, 0), (0, 0.2, 0), Q=4e-9)
    assert seg.density.value == pytest.approx(2e-8)
    helpers.check_total_charge(seg, 4e-9)


def test_both_given_and_zero_length():
    with pytest.raises(InvalidInputError, match="exactly one"):
        LineSegment((0, 0, 0), (1, 0, 0), Q=1e-9, Q_prime=1e-9)
    with pytest.raises(InvalidInputError, match="zero length"):
        LineSegment((1, 2, 3), (1, 2, 3), Q=1e-9)


def test_singular_on_the_segment_only():
    seg = LineSegment((0, 0, 0), (L, 0, 0), Q_prime=QP)
    with pytest.raises(SingularPointError):
        seg.check_points(np.array([[L / 2, 0, 0]]), "E")
    with pytest.raises(SingularPointError):
        seg.check_points(np.array([[L / 2, 0, 0]]), "V")
    seg.check_points(np.array([[2 * L, 0, 0]]), "E")  # extension: fine


def test_formula_off_the_line_and_on_the_extension():
    Qp, a = Param("Q_prime", QP), Param("a", L)
    seg = LineSegment((-a, 0, 0), (a, 0, 0), Q_prime=Qp)
    helpers.check_formula(seg, (0.03, 0.04, -0.02))
    helpers.check_formula(seg, (0.25, 0, 0))
    x = Var("x")
    E_f = seg.E_sym(sympy.Matrix([x.expr, 0, 0]), EPS0_SYM)
    assert E_f[1] == 0 and E_f[2] == 0
