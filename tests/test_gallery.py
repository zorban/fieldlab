"""The examples/ gallery is checked against the problem book's answers (first-gallery, D7).

Runs without Manim: only each example's system and results are used here. The views are checked
in tests/viz/test_gallery_views.py.
"""

from __future__ import annotations

import importlib.util
import random
import re
import subprocess
import sys
from functools import cache
from pathlib import Path

import pytest
import sympy

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
PICTURES = EXAMPLES / "slike"


def example_names() -> list[str]:
    return sorted(p.stem for p in EXAMPLES.glob("zadatak_*.py"))


@cache
def load(name: str):
    """Import examples/<name>.py as a module (examples/ is not a package)."""
    spec = importlib.util.spec_from_file_location(f"gallery_{name}", EXAMPLES / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# -- formulas ---------------------------------------------------------------------------------
def sym(name: str, real: bool = False) -> sympy.Symbol:
    """A plain symbol for the book's answers: positive, or only real for coordinates."""
    return sympy.Symbol(name, real=True) if real else sympy.Symbol(name, positive=True)


def plain(expr, real: tuple[str, ...] = ()) -> sympy.Expr:
    """A result's formula with fieldlab's own symbols (Params, ε₀, Vars) made plain symbols."""
    expr = sympy.sympify(expr)
    return expr.xreplace({s: sym(s.name, s.name in real) for s in expr.free_symbols})


def assert_same(result, book, real: tuple[str, ...] = (), what: str = "formula") -> None:
    """``result`` (a fieldlab formula) equals ``book`` for every allowed value of the symbols.

    Symbols are positive, except the coordinates named in ``real``. When sympy cannot simplify
    the difference to 0, both are compared at random values instead (to 1e-9).
    """
    mine = plain(result, real)
    if sympy.simplify(mine - book) == 0:
        return
    symbols = sorted(mine.free_symbols | book.free_symbols, key=lambda s: s.name)
    rng = random.Random(0)
    for _ in range(20):
        values = {s: rng.uniform(0.5, 2.0) * (rng.choice((-1, 1)) if s.name in real else 1)
                  for s in symbols}
        got, want = complex(mine.subs(values)), complex(book.subs(values))
        assert got == pytest.approx(want, rel=1e-9, abs=1e-12), (
            f"{what}: {mine} differs from the book's {book} at {values}")


# -- every example is checked ------------------------------------------------------------------
def test_every_example_has_a_test_and_a_picture():
    tests = {name for name in globals() if name.startswith("test_zadatak_")}
    for name in example_names():
        assert any(t.startswith(f"test_{name}") for t in tests), (
            f"examples/{name}.py has no test in tests/test_gallery.py: add test_{name}_...")
        assert (PICTURES / f"{name}.png").is_file(), (
            f"examples/{name}.py has no picture: run `uv run python scripts/gallery_images.py`")


IMPORT_CHECK = """
import importlib.util, sys
spec = importlib.util.spec_from_file_location("example", sys.argv[1])
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
assert "manim" not in sys.modules, "importing the example imported manim"
"""


@pytest.mark.parametrize("name", example_names())
def test_importing_an_example_prints_nothing_and_needs_no_manim(name):
    out = subprocess.run([sys.executable, "-c", IMPORT_CHECK, str(EXAMPLES / f"{name}.py")],
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout == "" and out.stderr == ""


# -- the examples -------------------------------------------------------------------------------
def test_zadatak_004_force_on_q3():
    ex = load("zadatak_004")
    F = ex.results(*ex.make_system())["Sila na Q3"]
    assert str(F) == "F = (0, -8.04e-11, 0) N"                 # the book: F3 = -8,04e-11 N i_y
    assert F.value[0] == pytest.approx(0, abs=1e-20)
    assert F.value[1] == pytest.approx(-8.04e-11, rel=1e-3)
    assert F.value[2] == 0


Q, Qp, a, eps0 = sym("Q"), sym("Q_prime"), sym("a"), sym("epsilon_0")
pi = sympy.pi


def test_zadatak_009_field_at_m_and_potential_at_origin():
    ex = load("zadatak_009")
    r = ex.results(ex.make_system())
    E = r["Polje u tački M"]
    book = sympy.sqrt(2) * Q / (16 * pi * eps0 * a**2) * sympy.Matrix([-1, -1, 2])
    for i in range(3):
        assert_same(E.formula[i], book[i], what=f"E component {i}")
    assert_same(r["Intenzitet polja u tački M"].formula, sympy.sqrt(3) * Q / (8 * pi * eps0 * a**2))
    V = r["Potencijal u koordinatnom početku"]
    assert V.formula == 0 and V.value == 0                      # zadatak 47: V = 0


def test_zadatak_019_field_on_the_rod_axis():
    ex = load("zadatak_019")
    r = ex.results(ex.make_system())
    E = r["Polje na osi štapa"]
    t = sym("t")
    for x0, sign in ((a + t, 1), (-(a + t), -1)):              # outside the rod, both sides
        mine = plain(E.formula[0], real=("x0",)).subs(sym("x0", real=True), x0)
        book = sign * Q / (4 * pi * eps0 * (x0**2 - a**2))     # Q sgn(x0) / (4πε₀(x0² − a²))
        assert_same(mine, book, what=f"E_x at x0 = {x0}")
    assert E.formula[1] == 0 and E.formula[2] == 0
    k = 1 / (4 * 3.141592653589793 * 8.8541878128e-12)          # Q = 1 nC, a = 10 cm, x0 = ±2a
    expected = k * 1e-9 / (0.2**2 - 0.1**2)
    assert r["Polje u x0 = 2a"].value[0] == pytest.approx(expected, rel=1e-3)
    assert r["Polje u x0 = -2a"].value[0] == pytest.approx(-expected, rel=1e-3)


def test_zadatak_027_loop_axis_field_potential_and_maximum():
    ex = load("zadatak_027")
    r = ex.results(ex.make_system())
    z = sym("z", real=True)
    E = r["Polje na osi"]
    assert E.formula[0] == 0 and E.formula[1] == 0
    assert_same(E.formula[2], Qp * a * z / (2 * eps0 * (a**2 + z**2) ** sympy.Rational(3, 2)),
                real=("z",), what="E_z on the axis")
    assert_same(r["Potencijal na osi"].formula, Qp * a / (2 * eps0 * sympy.sqrt(a**2 + z**2)),
                real=("z",), what="V on the axis")
    z_max = sorted((plain(v) for v in r["Polje je najjače u z"]), key=lambda v: v.subs(a, 1))
    assert len(z_max) == 2
    assert_same(z_max[0], -a / sympy.sqrt(2), what="lower z_max")
    assert_same(z_max[1], a / sympy.sqrt(2), what="upper z_max")
    E_max = r["Najjače polje (z = a/√2)"]
    assert_same(E_max.formula[2], sympy.sqrt(3) * Qp / (9 * eps0 * a), what="E_max")


def test_zadatak_028_semicircle_field_on_the_axis():
    ex = load("zadatak_028")
    r = ex.results(ex.make_system())
    z = sym("z", real=True)
    E = r["Polje u tački M(0, 0, z)"]
    root = (a**2 + z**2) ** sympy.Rational(3, 2)
    assert E.formula[0] == 0
    assert_same(E.formula[1], Q * a / (2 * pi**2 * eps0 * root), real=("z",), what="E_y")
    assert_same(E.formula[2], Q * z / (4 * pi * eps0 * root), real=("z",), what="E_z")
    k = 1 / (4 * 3.141592653589793 * 8.8541878128e-12)          # Q = 1 nC, a = 10 cm
    centre = r["Polje u centru (z = 0)"].value                   # the book: Q/(2π²ε₀a²) i_y
    assert centre[1] == pytest.approx(2 * k * 1e-9 / (3.141592653589793 * 0.1**2), rel=1e-3)
    assert centre[2] == pytest.approx(0, abs=1e-9)
    assert r["Polje u z = a"].value[2] == pytest.approx(k * 1e-9 * 0.1 / (2 * 0.1**2) ** 1.5,
                                                         rel=1e-3)


def test_index_links_every_example_and_its_picture():
    text = (EXAMPLES / "README.md").read_text(encoding="utf-8")
    targets = re.findall(r"\]\(([^)#\s]+)\)", text)
    for target in targets:
        if not target.startswith("http"):
            assert (EXAMPLES / target).resolve().exists(), f"examples/README.md links to {target}"
    for name in example_names():
        assert f"({name}.py)" in text and f"(slike/{name}.png)" in text, name
