"""Units spec scenarios."""

import math

import pytest

from fieldlab import units as u
from fieldlab.units import C, cm, deg, kV, m, mm, nC, pC, uC, μC


def test_prefixed_charge():
    assert 20 * pC == pytest.approx(20e-12, rel=1e-15)


def test_derived_unit():
    assert 30 * kV / cm == pytest.approx(3e6, rel=1e-15)


def test_surface_density():
    assert 1 * nC / m**2 == pytest.approx(1e-9, rel=1e-15)


def test_greek_micro_prefix():
    assert 2 * μC == 2 * uC


def test_semi_ring_in_degrees():
    assert 180 * deg == pytest.approx(math.pi, rel=1e-15)


def test_vacuum_permittivity():
    assert u.epsilon_0 == 8.8541878188e-12
    assert u.eps0 == u.epsilon_0


def test_elementary_charge():
    assert u.e == 1.602176634e-19


@pytest.mark.parametrize(
    "name,value",
    [("m", 1), ("km", 1e3), ("cm", 1e-2), ("mm", 1e-3), ("um", 1e-6), ("nm", 1e-9),
     ("C", 1), ("mC", 1e-3), ("uC", 1e-6), ("nC", 1e-9), ("pC", 1e-12),
     ("V", 1), ("mV", 1e-3), ("kV", 1e3), ("MV", 1e6),
     ("N", 1), ("mN", 1e-3), ("uN", 1e-6), ("nN", 1e-9),
     ("F", 1), ("uF", 1e-6), ("nF", 1e-9), ("pF", 1e-12),
     ("J", 1), ("mJ", 1e-3), ("uJ", 1e-6), ("rad", 1)],
)
def test_unit_values(name, value):
    assert getattr(u, name) == value


def test_every_micro_unit_has_a_greek_alias():
    for name in dir(u):
        if name.startswith("u") and len(name) == 2:
            assert getattr(u, "μ" + name[1]) == getattr(u, name)


def test_units_are_plain_floats():
    assert isinstance(mm, float) and isinstance(C, float)
