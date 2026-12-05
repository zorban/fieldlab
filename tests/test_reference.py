"""The independent reference integrals reproduce textbook values (task 4.2)."""

import math

import numpy as np
import pytest

from tests import reference as ref

K = 1 / (4 * math.pi * ref.EPS0)


def test_ring_on_axis():
    a, Q, z = 0.1, 1e-9, 0.05
    E, V = ref.ring(a, ref.uniform(Q / (2 * math.pi * a)), (0, 0, z))
    assert np.allclose(E, [0, 0, K * Q * z / (a**2 + z**2) ** 1.5], rtol=1e-9, atol=1e-12)
    assert V == pytest.approx(K * Q / math.hypot(a, z), rel=1e-9)


def test_disc_on_axis():
    a, rho_s, z = 0.1, 1e-9, 0.03
    E, V = ref.disc(a, ref.uniform(rho_s), (0, 0, z))
    Ez = rho_s / (2 * ref.EPS0) * (1 - z / math.hypot(z, a))
    assert E[2] == pytest.approx(Ez, rel=1e-8)
    assert V == pytest.approx(rho_s / (2 * ref.EPS0) * (math.hypot(z, a) - z), rel=1e-8)


@pytest.mark.slow
@pytest.mark.parametrize("r", [0.03, 0.25])
def test_uniform_ball(r):
    a, Q = 0.1, 1e-9
    rho = Q / (4 / 3 * math.pi * a**3)
    P = np.array([0.6, -0.48, 0.64]) * r  # |P| = r, off every axis
    E, V = ref.ball(a, ref.uniform(rho), P, epsrel=1e-8)
    if r < a:
        E_exact, V_exact = K * Q * r / a**3, K * Q * (3 * a**2 - r**2) / (2 * a**3)
    else:
        E_exact, V_exact = K * Q / r**2, K * Q / r
    assert np.linalg.norm(E) == pytest.approx(E_exact, rel=1e-6)
    assert V == pytest.approx(V_exact, rel=1e-6)
