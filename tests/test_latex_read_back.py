"""The LaTeX of real formulas is read back and worked out, so no factor or sign can get lost.

The printer puts factors in the book's order itself (change formulas-online, design D5).
"""

import math
import re

import pytest
import sympy

from fieldlab import (
    Arc,
    Ball,
    Disc,
    InfiniteLine,
    LineSegment,
    Param,
    PointCharge,
    Ring,
    SphereSurface,
    Strip,
    System,
    Var,
    settings,
)
from fieldlab.coords import r, s, x
from fieldlab.printing import flatex, latex_name
from fieldlab.symbolic import CONSTANTS
from fieldlab.units import deg
from tests.test_gallery import example_names, load

FUNCTIONS = {r"\ln": math.log, r"\sin": math.sin, r"\cos": math.cos, r"\tan": math.tan,
             r"\operatorname{arctg}": math.atan, r"\operatorname{asinh}": math.asinh}
ENDS = ("}", "]", r"\right", "+", "-", "&", r"\\", r"\end", "<", ">", r"\leq", r"\geq", r"\vee")
COMPARE = {r"\leq": lambda a, b: a <= b, r"\geq": lambda a, b: a >= b,
           "<": lambda a, b: a < b, ">": lambda a, b: a > b}


class Reader:
    """Works out the value of a formula written by ``flatex``."""

    def __init__(self, tex, values):
        self.rest, self.values = tex, values

    def skip(self, *texts):
        self.rest = self.rest.lstrip()
        for text in texts:
            if self.rest.startswith(text):
                self.rest = self.rest[len(text):]
                return text
        return None

    def need(self, text):
        assert self.skip(text), f"{text} expected at {self.rest[:60]!r}"

    def group(self):
        self.need("{")
        value = self.sum()
        self.need("}")
        return value

    def sum(self):
        sign = -1 if self.skip("-") else 1
        total = sign * self.product()
        while op := self.skip("+", "-"):
            total += (1 if op == "+" else -1) * self.product()
        return total

    def product(self):
        value = self.power()
        while True:
            if self.skip("/"):
                value /= self.power()
            elif self.skip(r"\cdot", r"\,"):
                value *= self.power()
            elif not self.rest.strip() or self.rest.lstrip().startswith(ENDS):
                return value
            else:
                assert not self.rest.lstrip()[0].isdigit(), f"no sign before {self.rest[:60]!r}"
                value *= self.power()

    def power(self):
        value = self.atom()
        return value ** self.group() if self.skip("^") else value

    def atom(self):
        if number := re.match(r"\s*(\d+(\.\d+)?)", self.rest):
            self.rest = self.rest[number.end():]
            return float(number[1])
        if self.skip(r"\frac"):
            return self.group() / self.group()
        if self.skip(r"\sqrt["):
            root = self.sum_until("]")
            return self.group() ** (1 / root)
        if self.skip(r"\sqrt"):
            return math.sqrt(self.group())
        if self.skip(r"\left("):
            return self.sum_until(r"\right)")
        if self.skip(r"\left|"):
            return abs(self.sum_until(r"\right|"))
        if self.skip(r"\begin{cases}"):
            return self.cases()
        if function := self.skip(*FUNCTIONS):
            power = self.group() if self.skip("^") else 1
            return FUNCTIONS[function](self.group()) ** power
        if name := self.skip(*sorted(self.values, key=len, reverse=True)):
            return self.values[name]
        return self.group()

    def sum_until(self, end):
        value = self.sum()
        self.need(end)
        return value

    def cases(self):
        found = []
        while True:
            self.need(r"\displaystyle")
            value = self.sum()
            self.need(r"& \text{for}\:")
            if self.condition():
                found.append(value)
            if not self.skip(r"\\[6pt]"):
                self.need(r"\end{cases}")
                return found[0]


    def condition(self):
        """One comparison or several joined by "or", as for a field that jumps on a surface."""
        left = self.sum()
        true = COMPARE[self.skip(*COMPARE)](left, self.sum())
        return self.condition() or true if self.skip(r"\vee") else true


def check(formula, values):
    """``values``: symbol → number, for everything in the formula."""
    names = {latex_name(symbol.name): float(value) for symbol, value in values.items()}
    names[r"\pi"] = math.pi
    for part in formula if isinstance(formula, sympy.MatrixBase) else [formula]:
        tex = flatex(part)
        assert not re.search(r"[+-]\s*[+-]", tex), tex
        reader = Reader(tex, names)
        # decimal numbers have six digits
        assert reader.sum() == pytest.approx(float(part.subs(values).evalf()), rel=1e-5), tex
        assert not reader.rest.strip(), f"not read: {reader.rest}"


def check_result(result, variables=(0.013, 0.31)):
    assert result.formula is not None
    for value in variables:
        free = {symbol: value for symbol in result.formula.free_symbols
                if symbol.name in result.variables}
        check(result.formula, {**CONSTANTS, **result.params, **free})


@pytest.mark.parametrize("name", example_names())
def test_the_examples(name):
    module = load(name)
    made = module.make_system()
    for result in module.results(*(made if isinstance(made, tuple) else (made,))).values():
        if getattr(result, "formula", None) is not None:
            check_result(result)


Q, Qp, rho_s, rho0 = (Param(n, v) for n, v in
                      (("Q", -2e-9), ("Q_prime", 1e-9), ("rho_s", 3e-9), ("rho0", 1e-6)))
a, b, width = Param("a", 0.05), Param("b", 0.12), Param("width", 0.02)
Y = Var("y")


@pytest.mark.parametrize("source, at", [
    (PointCharge(Q, at=(a, -b, 0)), (0, Y, 0)),
    (LineSegment((-a, 0, 0), (a, 0, 0), Q=Q), (b, Y, 0)),
    (LineSegment((0, 0, 0), (a, 0, 0), Q_prime=Qp * s / a), (0, Y, 0)),
    (InfiniteLine(Q_prime=Qp, through=(a, 0, 0)), (0, Y, 0)),
    (Strip(rho_s, x=(-a, width), y=0), (0, b, 0)),
    (Strip(rho_s * (1 + x / a), x=(-a, a), y=0), (0, b, 0)),
    (Ring(a, Q_prime=Qp), (0, 0, Y)),
    (Arc(a, angles=(0, 90 * deg), Q=Q), (0, 0, Y)),
    (Disc(a, rho_s=rho_s), (0, 0, Y)),
    (SphereSurface(a, Q=Q), (Y, 0, 0)),
    (Ball(a, rho=rho0), (Y, 0, 0)),
    (Ball(a, rho=rho0 * (1 - 0.3 * r / a)), (Y, 0, 0)),
], ids=lambda value: type(value).__name__ if not isinstance(value, tuple) else "")
def test_every_kind_of_source(source, at, monkeypatch):
    monkeypatch.setattr(settings, "formula_time_limit", 60.0)
    system = System(eps_r=Param("epsilon_r", 2.5))
    system.add(source)
    check_result(system.E(at=at))
    if not isinstance(source, InfiniteLine | Strip):     # these need a reference point
        check_result(system.V(at=at))
