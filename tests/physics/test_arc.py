"""Arc (charge-sources spec: Arc, Angles on rings, arcs, discs and spheres)."""

import math

import numpy as np
import pytest
import sympy

from fieldlab.errors import InvalidInputError, SingularPointError
from fieldlab.physics.electrostatics.sources.arc import Arc
from fieldlab.physics.electrostatics.sources.ring import Ring
from fieldlab.symbolic import EPS0 as EPS0_SYM
from fieldlab.symbolic import Param
from fieldlab.units import deg
from tests import reference as ref
from tests.physics import helpers

EPS0 = helpers.EPS0
A, LAM = 0.05, 2e-9


def test_semi_ring_at_its_centre():
    arc = Arc(A, angles=(0, 180 * deg), Q_prime=LAM)
    P = np.array([[0.0, 0, 0]])
    E = arc.E_num(P, EPS0)[0]
    assert helpers.rel_err(E, [0, -LAM / (2 * math.pi * EPS0 * A), 0]) < 1e-12
    assert arc.V_num(P, EPS0)[0] == pytest.approx(LAM / (4 * EPS0), rel=1e-12)


def test_default_angles_in_the_xy_plane():
    arc = Arc(A, angles=(0, 90 * deg), Q_prime=LAM)
    assert np.allclose(arc.frame.point_at(arc.center.num, A, 0), [A, 0, 0])
    assert np.allclose(arc.frame.point_at(arc.center.num, A, math.pi / 2), [0, A, 0])


def test_full_circle_equals_ring():
    arc = Arc(A, angles=(0, 360 * deg), Q_prime=LAM, normal=(1, 1, 0))
    ring = Ring(A, Q_prime=LAM, normal=(1, 1, 0))
    P = np.array([[0.02, -0.01, 0.03], [0.07, 0.0, 0.01]])
    assert helpers.rel_err(arc.E_num(P, EPS0), ring.E_num(P, EPS0)) < 1e-9
    assert np.allclose(arc.V_num(P, EPS0), ring.V_num(P, EPS0), rtol=1e-9)


@pytest.mark.parametrize(
    "angles,normal,zero",
    [((0, math.pi), (0, 0, 1), None),
     ((-0.3, 1.2), (0, 1, 1), None),
     ((1.0, 5.5), (1, 0, 0), (0, 1, 1))],
)
def test_reference_and_gradient(angles, normal, zero):
    arc = Arc(A, angles=angles, Q_prime=LAM, center=(0.01, 0, -0.02), normal=normal,
              zero_direction=zero)
    pts = helpers.random_points(6, 0.08, seed=17, center=arc.center.num,
                                keep=lambda p: arc.distance(p[None])[0] > 1e-3 * A)

    def reference(p):
        return ref.arc(A, angles[0], angles[1], ref.uniform(LAM), p, center=arc.center.num,
                       normal=normal, zero_direction=zero)

    helpers.check_reference(arc, reference, pts)
    helpers.check_gradient(arc, pts, h=1e-7)


def test_on_axis_off_centre_matches_reference():
    arc = Arc(A, angles=(0.2, 2.0), Q_prime=LAM)
    p = np.array([0.0, 0.0, 0.03])
    helpers.check_reference(arc, lambda q: ref.arc(A, 0.2, 2.0, ref.uniform(LAM), q), [p])


def test_singular_on_the_arc_but_not_on_the_missing_part():
    arc = Arc(A, angles=(0, 180 * deg), Q_prime=LAM)
    with pytest.raises(SingularPointError):
        arc.check_points(np.array([[0, A, 0]]), "E")
    with pytest.raises(SingularPointError):
        arc.check_points(np.array([[0, A, 0]]), "V")
    arc.check_points(np.array([[0, -A, 0]]), "E")  # the missing half of the circle: fine


@pytest.mark.parametrize("angles", [(0, 0), (1, 0.5), (0, 7.0), (0,), "x"])
def test_invalid_angles(angles):
    with pytest.raises(InvalidInputError, match="angles"):
        Arc(A, angles=angles, Q_prime=LAM)


def test_formula_on_axis_and_numeric_off_axis():
    a, q = Param("a", A), Param("Q_prime", LAM)
    arc = Arc(a, angles=(0, 180 * deg), Q_prime=q)
    E_f, V_f = helpers.check_formula(arc, (0, 0, 0))
    assert sympy.simplify(E_f[1] + q.expr / (2 * sympy.pi * EPS0_SYM * a.expr)) == 0
    assert sympy.simplify(V_f - q.expr / (4 * EPS0_SYM)) == 0
    helpers.check_formula(arc, (0, 0, 0.02))
    assert arc.E_sym(sympy.Matrix([0.01, 0, 0]), EPS0_SYM) is None


def test_total_charge():
    helpers.check_total_charge(Arc(A, angles=(0, 90 * deg), Q_prime=LAM), LAM * A * math.pi / 2)
    assert Arc(A, angles=(0, 90 * deg), Q=1e-9).density.value == pytest.approx(
        1e-9 / (A * math.pi / 2))
