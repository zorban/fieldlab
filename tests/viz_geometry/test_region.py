"""Region, cross-section planes, units and ticks (system-view spec; design D3)."""

import numpy as np
import pytest

from fieldlab import InvalidInputError, Param
from fieldlab.units import m, mm
from fieldlab.viz.region import (
    Plane,
    auto_region,
    choose_unit,
    explicit_region,
    nice_ticks,
    parse_plane,
)

A = 0.2
PROBLEM_4 = np.array([[-A, 0, 0], [A, 0, 0], [0, 2 * A, 0]])


def test_default_region_contains_problem_4_with_margin():
    region = auto_region(PROBLEM_4)
    assert np.all(region.contains(PROBLEM_4))
    gap = np.minimum(PROBLEM_4 - region.lo, region.hi - PROBLEM_4)
    assert np.all(gap > 0.1 * region.size)        # none of them on the edge


def test_flat_system_gets_a_thick_region():
    region = auto_region(PROBLEM_4)                 # all charges in z = 0
    assert region.sides[2] >= 0.5 * region.size


def test_explicit_region_with_params():
    a = Param("a", 0.1 * m)
    region = explicit_region(((-a, a), (-a, a), (-a, a)))
    assert np.allclose(region.lo, -0.1) and np.allclose(region.hi, 0.1)


def test_invalid_range_names_the_axis():
    with pytest.raises(InvalidInputError, match=r"x range \(0.2, 0.1\).*start must be below"):
        explicit_region(((0.2, 0.1), (0, 1), (0, 1)))


def test_region_must_have_three_ranges():
    with pytest.raises(InvalidInputError, match="three ranges"):
        explicit_region(((0, 1), (0, 1)))


def test_single_point_gets_one_metre_half_width():
    region = auto_region(np.array([[0.3, 0.0, 0.0]]))     # e.g. one infinite line's point
    assert np.allclose(region.sides, 2.0) and np.allclose(region.center, (0.3, 0, 0))


def test_one_scale_on_every_axis():
    region = explicit_region(((0, 2), (0, 1), (0, 0.5)))
    assert region.scale == pytest.approx(3.0)
    assert np.allclose(region.to_scene([[2, 1, 0.5]]), [[3, 1.5, 0.75]])


@pytest.mark.parametrize("spec,axis,value", [
    ("z=0", 2, 0.0), ("y = -0.01", 1, -0.01), ("x=1e-3", 0, 1e-3), (("y", 0.02), 1, 0.02),
])
def test_plane_forms(spec, axis, value):
    plane = parse_plane(spec)
    assert (plane.axis, plane.value) == (axis, pytest.approx(value))


def test_plane_with_param():
    h = Param("h", 10 * mm)
    assert parse_plane(("y", -h)) == Plane(1, -0.01)


@pytest.mark.parametrize("spec", ["x+y=0", "w=1", "z", ("w", 1), 3])
def test_unsupported_plane_shows_the_forms(spec):
    with pytest.raises(InvalidInputError, match=r'"z=0".*\("y", h\)'):
        parse_plane(spec)


def test_in_plane_axes_are_right_handed():
    assert Plane(2, 0).in_plane == (0, 1)
    assert Plane(1, 0).in_plane == (0, 2)
    assert Plane(0, 0).in_plane == (1, 2)


@pytest.mark.parametrize("half,unit", [(15e-3, "mm"), (0.2, "cm"), (2.0, "m"), (40e-3, "mm"),
                                       (60e-3, "cm")])
def test_unit_choice(half, unit):
    assert choose_unit(2 * half)[0] == unit


@pytest.mark.parametrize("lo,hi", [(-15, 15), (-20, 20), (0, 7), (-2, 2), (-0.3, 0.9),
                                   (12, 13), (-123, 456), (-1.4, 1.4), (-36, 36)])
def test_tick_counts(lo, hi):
    """4–6 ticks where a 1, 2, 2.5 or 5 step allows it (±15 does not), never fewer than 3."""
    ticks = nice_ticks(lo, hi)
    assert 3 <= len(ticks) <= 7
    assert np.all((ticks >= lo - 1e-9) & (ticks <= hi + 1e-9))


@pytest.mark.parametrize("lo,hi", [(-20, 20), (0, 7), (-2, 2), (-123, 456), (-1.4, 1.4)])
def test_tick_counts_preferred(lo, hi):
    assert 4 <= len(nice_ticks(lo, hi)) <= 6
