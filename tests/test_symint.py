"""Time-limited symbolic integration (design D17)."""

import time

import pytest
import sympy

from fieldlab import settings
from fieldlab.physics.electrostatics import symint
from fieldlab.symbolic import Param

x = sympy.Symbol("x", real=True)
HARD = sympy.sqrt(1 + x**3) * sympy.atan(x) / (1 + x**5)  # sympy needs well over a minute


@pytest.fixture(autouse=True)
def fresh_cache():
    symint.clear_cache()
    yield
    symint.clear_cache()


def test_simple_integral_returns_formula():
    a = Param("a", 2.0).expr
    result = symint.integrate(x**2 / a, (x, 0, a), timeout=60)
    assert sympy.simplify(result - a**2 / 3) == 0


def test_param_symbols_survive_the_round_trip():
    a = Param("a", 2.0).expr
    result = symint.integrate(a * x, (x, 0, 1), timeout=60)
    assert result.free_symbols == {a}


def test_hard_integral_times_out_and_worker_is_replaced():
    symint.integrate(x, (x, 0, 1), timeout=60)  # make sure a worker is running
    before = symint.worker_pid()
    start = time.monotonic()
    assert symint.integrate(HARD, (x, 0, 1), timeout=1.0) is None
    assert time.monotonic() - start < 1.0 + 2.0
    assert symint.worker_pid() is None  # killed
    symint.integrate(x**3, (x, 0, 1), timeout=60)
    assert symint.worker_pid() not in (None, before)


def test_second_call_hits_the_cache():
    symint.integrate(x**4, (x, 0, 1), timeout=60)
    symint.shutdown()
    start = time.monotonic()
    assert symint.integrate(x**4, (x, 0, 1), timeout=60) == sympy.Rational(1, 5)
    assert time.monotonic() - start < 0.05
    assert symint.worker_pid() is None  # answered without a worker


def test_unevaluated_integral_counts_as_failure():
    f = sympy.Function("f")
    assert symint.integrate(f(x), (x, 0, 1), timeout=60) is None


def test_default_time_limit_comes_from_settings(monkeypatch):
    monkeypatch.setattr(settings, "formula_time_limit", 0.01)
    symint.shutdown()
    start = time.monotonic()
    assert symint.integrate(x**5, (x, 0, 1)) is None
    assert time.monotonic() - start < 0.5
