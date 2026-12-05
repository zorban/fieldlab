"""Strip (charge-sources spec: Very long strip)."""

import math

import numpy as np
import pytest
import sympy

from fieldlab.errors import InvalidInputError, SingularPointError
from fieldlab.physics.electrostatics.sources.strip import Strip
from fieldlab.symbolic import EPS0 as EPS0_SYM
from fieldlab.symbolic import Param
from tests import reference as ref
from tests.physics import helpers

EPS0 = helpers.EPS0
A, SIGMA = 0.01, 3e-9


def test_field_above_the_center():
    strip = Strip(SIGMA, x=(-A, A), y=0)
    h = 0.02
    E = strip.E_num(np.array([[0, h, 0.7]]), EPS0)[0]
    expected = SIGMA / (math.pi * EPS0) * math.atan(A / h)
    assert E == pytest.approx([0, expected, 0], rel=1e-12, abs=1e-12 * expected)


def test_very_wide_strip_is_a_plane():
    strip = Strip(SIGMA, x=(-1e6 * 0.01, 1e6 * 0.01), y=0)
    E = strip.E_num(np.array([[0.003, 0.01, 0.0]]), EPS0)[0]
    assert E[1] == pytest.approx(SIGMA / (2 * EPS0), rel=1e-5)


ORIENTATIONS = [
    dict(x=(-A, 2 * A), y=0.004),  # width x, plane y = 0.004, long along z
    dict(y=(-A, A), z=-0.002),  # width y, plane z, long along x
    dict(z=(0, A), x=0.003),  # width z, plane x, long along y
]


@pytest.mark.parametrize("placement", ORIENTATIONS)
def test_reference_and_gradient_in_every_orientation(placement):
    strip = Strip(SIGMA, **placement)
    ref_point = np.array([0.05, -0.04, 0.03])
    pts = helpers.random_points(6, 0.04, seed=13,
                                keep=lambda p: strip.distance(p[None])[0] > 1e-3 * strip.size)

    def reference(p):
        return ref.strip(lambda u: SIGMA, strip.width_axis, (strip.u1, strip.u2),
                         strip.plane_axis, strip.plane, p, ref_point)

    helpers.check_reference(strip, reference, pts, ref_point=ref_point)
    helpers.check_gradient(strip, pts, h=1e-7)


def test_long_axis_does_not_matter():
    strip = Strip(SIGMA, x=(-A, A), y=0)
    P = np.array([[0.004, 0.003, 0.0], [0.004, 0.003, 123.0]])
    assert np.allclose(strip.E_num(P, EPS0)[0], strip.E_num(P, EPS0)[1], rtol=1e-15)


@pytest.mark.parametrize(
    "kwargs",
    [dict(), dict(x=(-A, A)), dict(x=(-A, A), y=(0, 1)), dict(x=(-A, A), y=0, z=0), dict(x=0, y=0)],
)
def test_invalid_placement_shows_the_form(kwargs):
    with pytest.raises(InvalidInputError, match=r"Strip\(rho_s, x=\(-a, a\), y=-h\)"):
        Strip(SIGMA, **kwargs)


def test_empty_width_and_Q():
    with pytest.raises(InvalidInputError, match="empty"):
        Strip(SIGMA, x=(A, A), y=0)
    with pytest.raises(InvalidInputError, match="takes rho_s"):
        Strip(Q=1e-9, x=(-A, A), y=0)


def test_reversed_range_is_accepted():
    a = Strip(SIGMA, x=(A, -A), y=0)
    b = Strip(SIGMA, x=(-A, A), y=0)
    P = np.array([[0.003, 0.002, 0]])
    assert np.allclose(a.E_num(P, EPS0), b.E_num(P, EPS0))


def test_field_on_the_strip_raises_but_potential_is_fine():
    strip = Strip(SIGMA, x=(-A, A), y=0)
    with pytest.raises(SingularPointError, match="just above or below"):
        strip.check_points(np.array([[0.002, 0, 5.0]]), "E")
    strip.check_points(np.array([[0.002, 0, 5.0]]), "V")
    strip.check_points(np.array([[2 * A, 0, 0]]), "E")  # in the plane, beside the strip: fine


def test_formula():
    rho_s, a, h = Param("rho_s", SIGMA), Param("a", A), Param("h", 0.02)
    strip = Strip(rho_s, x=(-a, a), y=0)
    E_f = strip.E_sym(sympy.Matrix([0, h.expr, 0]), EPS0_SYM)
    expected = rho_s.expr / (sympy.pi * EPS0_SYM) * sympy.atan(a.expr / h.expr)
    assert sympy.simplify(E_f[1] - expected) == 0
    assert E_f[0] == 0 and E_f[2] == 0
    helpers.check_formula(strip, (0.004, 0.006, 0.1))
    helpers.check_formula(strip, (0.03, 0, 0))  # in the plane, beside the strip
