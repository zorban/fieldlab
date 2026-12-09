"""System: superposition of charge sources in a uniform medium."""

from __future__ import annotations

import math

import numpy as np
import sympy

from fieldlab.errors import InvalidInputError, NotSupportedError, ReferenceRequiredError
from fieldlab.physics.electrostatics.sources.base import Source
from fieldlab.physics.electrostatics.sources.point import PointCharge
from fieldlab.physics.media import Medium
from fieldlab.printing import simplify_capped
from fieldlab.results import ScalarResult, VectorResult
from fieldlab.symbolic import CONSTANTS, Input, VarSymbol, as_point, merge_params

REFERENCE_MESSAGE = (
    "the potential of an infinite body (infinite line or strip) has no zero at infinity, so V "
    "needs a reference point where V = 0: create the system with System(reference=(x, y, z)) or "
    "ask V(at, reference=(x, y, z)); or ask for a voltage between two points with "
    "System.voltage(A, B), which needs no reference"
)


class _Point:
    """An evaluation point: numbers and formulas of its coordinates, and its free variables."""

    def __init__(self, at, what: str, *, allow_var: bool):
        self.inputs: list[Input] = as_point(at, what, allow_var=allow_var)
        self.sym = sympy.Matrix([i.expr for i in self.inputs])
        self.params = merge_params(*(i.params for i in self.inputs))
        self.vars = sorted({s for s in self.sym.free_symbols if isinstance(s, VarSymbol)},
                           key=lambda s: s.name)
        self.num = None if self.vars else np.array([[i.value for i in self.inputs]])
        self.symbolic = any(i.symbolic for i in self.inputs)

    def at_values(self, values: dict[str, np.ndarray]) -> np.ndarray:
        """The N×3 points for given values of the free variables."""
        n = len(next(iter(values.values())))
        cols = []
        for expr in self.sym:
            f = sympy.lambdify(self.vars, expr.subs(self.params), modules="numpy")
            cols.append(np.broadcast_to(np.asarray(f(*(values[v.name] for v in self.vars)),
                                        dtype=float), (n,)))
        return np.stack(cols, axis=1)


class System:
    """Charge sources in one uniform medium; fields, potentials, voltages and forces add up.

    Example (book problem 4, chapter 1)::

        from fieldlab import PointCharge, System
        from fieldlab.units import m, pC
        a = 0.2 * m
        s = System()                                   # air; System(eps_r=4) for a dielectric
        s.add(PointCharge(20 * pC, at=(-a, 0, 0)))
        s.add(PointCharge(20 * pC, at=(a, 0, 0)))
        q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * a, 0)))
        print(s.E(at=(0, a, 0)))
        print(s.force_on(q3))                          # F = (0, -8.04e-11, 0) N

    ``medium`` is ``"air"`` (default) or ``"vacuum"``; or give ``eps_r`` (a number or Param).
    ``reference`` is the point where V = 0, needed for V when the system has an infinite source.
    """

    def __init__(self, medium: str | None = None, *, eps_r=None, reference=None):
        self.medium = Medium.create(medium, eps_r)
        self.reference = None if reference is None else _Point(reference, "reference",
                                                                allow_var=False)
        self._entries: list[tuple[Source, str]] = []

    # -- sources ----------------------------------------------------------------------------------
    def add(self, source: Source) -> Source:
        """Add a source and return it (keep it for later calls such as ``force_on``)."""
        if not isinstance(source, Source):
            raise InvalidInputError(
                f"System.add expects a charge source such as PointCharge(...) or Ring(...); "
                f"got {source!r}"
            )
        if any(s is source for s, _ in self._entries):
            raise InvalidInputError(f"{self.name_of(source)} is already in this system")
        names = {n for _, n in self._entries}
        if source.name is not None:
            if source.name in names:
                raise InvalidInputError(
                    f"the name {source.name!r} is already used in this system; give each source "
                    "its own name"
                )
            name = source.name
        else:
            i = 1 + sum(1 for s, _ in self._entries if s.auto_prefix == source.auto_prefix)
            while f"{source.auto_prefix}{i}" in names:
                i += 1
            name = f"{source.auto_prefix}{i}"
        self._entries.append((source, name))
        return source

    @property
    def sources(self) -> list[Source]:
        return [s for s, _ in self._entries]

    def name_of(self, source: Source) -> str:
        """The source's name in this system (given or automatic)."""
        for s, n in self._entries:
            if s is source:
                return n
        return source.name or source.body

    def _params(self, *points: _Point | None):
        dicts = [s.params for s in self.sources] + [self.medium.params]
        dicts += [p.params for p in points if p is not None]
        return merge_params(*dicts)

    def _symbolic(self, *points: _Point | None) -> bool:
        return (any(s.symbolic for s in self.sources) or bool(self.medium.params)
                or any(p.symbolic for p in points if p is not None))

    # -- numbers ----------------------------------------------------------------------------------
    def _E_values(self, P: np.ndarray, sources=None) -> np.ndarray:
        eps = self.medium.eps
        total = np.zeros((len(P), 3))
        for s in self.sources if sources is None else sources:
            s.check_points(P, "E")
            total += s.E_num(P, eps)
        return total

    def _V_values(self, P: np.ndarray) -> np.ndarray:
        eps = self.medium.eps
        total = np.zeros(len(P))
        for s in self.sources:
            s.check_points(P, "V")
            total += s.V_num(P, eps)
        return total

    def _reference(self, reference) -> _Point | None:
        ref = self.reference if reference is None else _Point(reference, "reference",
                                                               allow_var=False)
        if ref is None and any(s.infinite for s in self.sources):
            raise ReferenceRequiredError(REFERENCE_MESSAGE)
        return ref

    # -- formulas ---------------------------------------------------------------------------------
    def _sum_formulas(self, method: str, point: _Point, sources=None):
        """Sum of the sources' formulas at ``point``, or None if one has none there."""
        p_num = None if point.num is None else point.num[0]
        return self._sum_at(method, point.sym, p_num, sources)

    def _sum_at(self, method: str, p_sym, p_num, sources=None):
        eps = self.medium.eps_sym
        total = sympy.zeros(3, 1) if method == "E_sym" else sympy.Integer(0)
        for s in self.sources if sources is None else sources:
            f = getattr(s, method)(p_sym, eps, p_num)
            if f is None:
                return None
            total = total + f
        return total

    def _finish(self, formula, params, has_vars: bool):
        """Simplify, and drop a formula that does not evaluate to a finite number (for example
        0·∞ where a Param's value puts the point on a special plane)."""
        if formula is None:
            return None
        formula = simplify_capped(formula)
        if not has_vars:
            value = formula.subs({**params, **CONSTANTS}).evalf()
            parts = list(value) if isinstance(value, sympy.MatrixBase) else [value]
            try:
                if not all(math.isfinite(complex(v).real) for v in parts):
                    return None
            except TypeError:
                return None
        return formula

    def _result(self, cls, name, unit, points, value_fn, formula_fn):
        """Build a result for single points: number, formula and the evaluator for Vars."""
        params = self._params(*points)
        symbolic = self._symbolic(*points)
        variables = sorted({v.name for p in points for v in p.vars})
        formula = self._finish(formula_fn(), params, bool(variables)) if symbolic else None
        if variables:
            def evaluator(values):
                return value_fn(*(p.at_values(values) if p.vars else
                                  np.repeat(p.num, len(next(iter(values.values()))), axis=0)
                                  for p in points))

            return cls(name, unit, None, formula, numeric_only=formula is None,
                       params=params, variables=tuple(variables), evaluator=evaluator)
        value = value_fn(*(p.num for p in points))[0]
        return cls(name, unit, value, formula, numeric_only=symbolic and formula is None,
                   params=params)

    # -- public calculations ----------------------------------------------------------------------
    @staticmethod
    def _array(at) -> np.ndarray | None:
        """``at`` as an N×3 float array when it is one, else None (a single point)."""
        if isinstance(at, np.ndarray) and at.ndim == 2:
            if at.shape[1] != 3:
                raise InvalidInputError(f"an array of points must have shape (N, 3); "
                                        f"got {at.shape}")
            return np.asarray(at, dtype=float)
        return None

    def E(self, at):
        """Electric field [V/m] at a point (a vector result), or at an N×3 array of points
        (an N×3 numpy array)."""
        P = self._array(at)
        if P is not None:
            return self._E_values(P)
        point = _Point(at, "at", allow_var=True)
        return self._result(VectorResult, "E", "V/m", [point], self._E_values,
                            lambda: self._sum_formulas("E_sym", point))

    def V(self, at, reference=None):
        """Potential [V] at a point (a scalar result), or at an N×3 array of points (a numpy
        array). Zero at infinity, or at the reference point when one is given."""
        ref = self._reference(reference)
        if ref is not None:
            for s in self.sources:
                s.check_points(ref.num, "V")

        def values(P):
            v = self._V_values(P)
            return v if ref is None else v - self._V_values(ref.num)[0]

        P = self._array(at)
        if P is not None:
            return values(P)
        point = _Point(at, "at", allow_var=True)

        def formula():
            f = self._sum_formulas("V_sym", point)
            if f is None or ref is None:
                return f
            f_ref = self._sum_formulas("V_sym", ref)
            return None if f_ref is None else f - f_ref

        return self._result(ScalarResult, "V", "V", [point] + ([ref] if ref else []),
                            lambda p, *_: values(p), formula)

    def voltage(self, A, B):
        """Voltage U_AB = V(A) − V(B) [V]; needs no reference point."""
        a = _Point(A, "A", allow_var=True)
        b = _Point(B, "B", allow_var=True)

        def values(PA, PB):
            return self._V_values(PA) - self._V_values(PB)

        def formula():
            fa = self._sum_formulas("V_sym", a)
            fb = None if fa is None else self._sum_formulas("V_sym", b)
            return None if fb is None else fa - fb

        return self._result(ScalarResult, "U", "V", [a, b], values, formula)

    def _check_force_target(self, source) -> None:
        """The errors of ``force_on`` for a source it cannot take (also used by drawing)."""
        if not any(s is source for s in self.sources):
            raise InvalidInputError(
                f"{source!r} is not in this system; add it with System.add first"
            )
        if source.infinite:
            raise NotSupportedError(
                f"forces on infinite bodies ({source.body}) are not supported yet"
            )

    def force_on(self, source: Source) -> VectorResult:
        """Force [N] on ``source`` from all the other sources in the system.

        A point charge gets Q·E (with a formula when available); a finite body is integrated
        over numerically. Forces on infinite bodies are not supported yet.
        """
        self._check_force_target(source)
        others = [s for s in self.sources if s is not source]
        params = self._params()
        symbolic = self._symbolic()
        if isinstance(source, PointCharge):
            P = source.at.num.reshape(1, 3)
            value = source.Q * self._E_values(P, others)[0]
            formula = None
            if symbolic:
                E = self._sum_at("E_sym", source.at.sym, P[0], others)
                formula = None if E is None else self._finish(source.density.expr * E, params,
                                                              False)
            return VectorResult("F", "N", value, formula,
                                numeric_only=symbolic and formula is None, params=params)
        value = source.integrate_charge(lambda nodes: self._E_values(nodes, others))
        return VectorResult("F", "N", np.asarray(value, dtype=float), None,
                            numeric_only=symbolic, params=params)

    # -- drawing ----------------------------------------------------------------------------------
    def view(self, cross_section=None, *, region=None, legend: bool = True, labels: bool = True,
             axes: bool = True, show_title: bool = True, alphabet: str | None = None,
             text_size: str | float | None = None, theme: str | None = None):
        """A drawing of this system (needs the ``viz`` extra: Manim CE, ffmpeg and LaTeX).

        Example (book problem 4, chapter 1)::

            from fieldlab import PointCharge, System
            from fieldlab.units import m, pC
            a = 0.2 * m
            s = System()
            s.add(PointCharge(20 * pC, at=(-a, 0, 0), name="Q1"))
            s.add(PointCharge(20 * pC, at=(a, 0, 0), name="Q2"))
            q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * a, 0), name="Q3"))
            view = s.view()                    # 3D; s.view(cross_section="z=0") for a 2D cut
            view.field_lines()
            view.forces(on=q3)
            view.show()                        # quick preview; view.render("zadatak_004.mp4")

        ``cross_section`` is a plane such as ``"z=0"`` or ``("y", h)``. ``region`` is
        ``((x1, x2), (y1, y2), (z1, z2))`` in metres (default: fitted to the system).
        ``legend`` and ``labels`` turn the legend and the body names on or off, and
        ``axes=False`` draws no axes, ``show_title=False`` no title (``view.legend``,
        ``view.labels``, ``view.axes`` and ``view.show_title`` change them later).
        On-screen words are in Serbian Cyrillic; ``alphabet="latin"`` (or
        ``fieldlab.settings.alphabet``) switches them to Serbian Latin. Names and formulas always
        use Latin letters.
        ``text_size`` is ``"small"``, ``"medium"`` (the default, or ``fieldlab.settings.text_size``)
        or ``"large"``, or a number from 0.5 to 3 that scales all text. ``theme`` is
        ``"screen"`` (light on black, the default, or ``fieldlab.settings.theme``) or ``"print"``
        (white background and black text, for exams: ``view.render("slika.svg")``).
        """
        from fieldlab.viz.view import View  # imported here: calculations never load manim

        return View(self, cross_section=cross_section, region=region, legend=legend,
                    labels=labels, axes=axes, show_title=show_title, alphabet=alphabet,
                    text_size=text_size, theme=theme)

    def __repr__(self) -> str:
        names = ", ".join(n for _, n in self._entries) or "empty"
        return f"<System in {self.medium.name}: {names}>"

