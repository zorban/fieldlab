"""System construction, medium and adding sources (electrostatic-system spec, task 8.1)."""

import numpy as np
import pytest

from fieldlab.errors import InvalidInputError
from fieldlab.physics.electrostatics.sources.point import PointCharge
from fieldlab.physics.electrostatics.sources.ring import Ring
from fieldlab.physics.electrostatics.system import System
from fieldlab.symbolic import Param, Var
from fieldlab.units import pC


def test_default_medium_is_air():
    s = System()
    assert s.medium.name == "air" and s.medium.eps_r == 1.0
    assert System(medium="vacuum").medium.eps_r == 1.0


def test_dielectric_medium_scales_e_and_v():
    air, oil = System(), System(eps_r=4)
    for s in (air, oil):
        s.add(PointCharge(1e-9))
    P = (0.1, 0.2, 0.0)
    assert np.allclose(np.array(oil.E(at=P)), np.array(air.E(at=P)) / 4, rtol=1e-14)
    assert float(oil.V(at=P)) == pytest.approx(float(air.V(at=P)) / 4, rel=1e-14)
    assert System(eps_r=Param("epsilon_r", 2.5)).medium.eps_r == 2.5


@pytest.mark.parametrize("kwargs", [dict(medium="water"), dict(eps_r=0), dict(eps_r=-2),
                                    dict(medium="air", eps_r=2)])
def test_bad_medium_lists_accepted_forms(kwargs):
    with pytest.raises(InvalidInputError) as info:
        System(**kwargs)
    for form in ('"air"', '"vacuum"', "eps_r="):
        assert form in str(info.value)


def test_var_is_not_a_medium():
    with pytest.raises(InvalidInputError, match="only supported in evaluation points"):
        System(eps_r=Var("k"))


def test_add_returns_the_same_source():
    s = System()
    q3 = s.add(PointCharge(-50 * pC, at=(0, 0.4, 0), name="Q3"))
    assert isinstance(q3, PointCharge) and s.sources == [q3]


def test_duplicate_name_is_named_in_the_error():
    s = System()
    s.add(PointCharge(1e-9, name="Q1"))
    with pytest.raises(InvalidInputError, match="'Q1'"):
        s.add(PointCharge(2e-9, at=(1, 0, 0), name="Q1"))


def test_same_source_twice():
    s = System()
    q = s.add(PointCharge(1e-9))
    with pytest.raises(InvalidInputError, match="already in this system"):
        s.add(q)


def test_automatic_names_by_kind_and_order():
    s = System()
    q1 = s.add(PointCharge(1e-9))
    ring = s.add(Ring(0.05, Q=1e-9))
    q2 = s.add(PointCharge(1e-9, at=(1, 0, 0)))
    assert [s.name_of(x) for x in (q1, ring, q2)] == ["Q1", "Ring1", "Q2"]
    named = s.add(PointCharge(1e-9, at=(2, 0, 0), name="Q4"))
    fourth = s.add(PointCharge(1e-9, at=(3, 0, 0)))
    assert s.name_of(named) == "Q4"
    assert s.name_of(fourth) == "Q5"  # the 4th point charge, but Q4 is taken
    assert repr(s) == "<System in air: Q1, Ring1, Q2, Q4, Q5>"


def test_automatic_name_never_collides_with_a_given_one():
    s = System()
    s.add(PointCharge(1e-9, name="Q1"))
    q = s.add(PointCharge(1e-9, at=(1, 0, 0)))
    assert s.name_of(q) == "Q2"


def test_only_sources_can_be_added():
    with pytest.raises(InvalidInputError, match="charge source"):
        System().add((0, 0, 0))


def test_reference_point_has_no_free_variable():
    with pytest.raises(InvalidInputError, match="only supported in evaluation points"):
        System(reference=(Var("x"), 0, 0))
