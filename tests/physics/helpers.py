"""Shared checks for every charge source (task 4.4).

* :func:`check_reference`: numeric E/V against an independent Coulomb integral;
* :func:`check_gradient`: E ≈ −∇V by central differences;
* :func:`check_formula`: the formula (Params and ε₀ replaced by values) equals the number;
* :func:`check_total_charge`.
"""

from __future__ import annotations

import numpy as np
import sympy

from fieldlab.symbolic import CONSTANTS, VarSymbol
from fieldlab.symbolic import EPS0 as EPS0_SYM

EPS0 = 8.8541878188e-12


def random_points(n, scale, *, seed=0, center=(0, 0, 0), keep=None):
    """``n`` seeded random points in a cube of half-width ``scale``, filtered by ``keep``."""
    rng = np.random.default_rng(seed)
    out = []
    while len(out) < n:
        p = np.asarray(center, float) + rng.uniform(-scale, scale, 3)
        if keep is None or keep(p):
            out.append(p)
    return np.array(out)


def rel_err(a, b) -> float:
    a, b = np.asarray(a, float), np.asarray(b, float)
    scale = max(float(np.linalg.norm(b)), 1e-300)
    return float(np.linalg.norm(a - b)) / scale


def check_reference(source, reference, points, *, eps_r=1.0, rtol=1e-6, ref_point=None):
    """``reference(p) -> (E, V)``. For infinite sources V is compared as V(p) - V(ref_point)."""
    P = np.atleast_2d(np.asarray(points, float))
    eps = eps_r * EPS0
    E = source.E_num(P, eps)
    V = source.V_num(P, eps)
    if ref_point is not None:
        V = V - source.V_num(np.atleast_2d(ref_point), eps)[0]
    for i, p in enumerate(P):
        E_ref, V_ref = reference(p)
        assert rel_err(E[i], E_ref) <= rtol, f"E at {p}: {E[i]} vs {E_ref}"
        assert abs(V[i] - V_ref) <= rtol * max(abs(V_ref), 1e-300), f"V at {p}: {V[i]} vs {V_ref}"


def check_gradient(source, points, h, *, eps_r=1.0, rtol=1e-5):
    P = np.atleast_2d(np.asarray(points, float))
    eps = eps_r * EPS0
    E = source.E_num(P, eps)
    for i, p in enumerate(P):
        grad = np.empty(3)
        for k in range(3):
            d = np.zeros(3)
            d[k] = h
            v = source.V_num(np.array([p + d, p - d]), eps)
            grad[k] = (v[0] - v[1]) / (2 * h)
        assert rel_err(-grad, E[i]) <= rtol, f"-grad V at {p}: {-grad} vs E {E[i]}"


def formula_number(expr, params, extra=None):
    subs = {**params, **CONSTANTS, **(extra or {})}
    value = expr.subs(subs).evalf(30)
    if isinstance(value, sympy.MatrixBase):
        return np.array([float(c) for c in value])
    return float(value)


def check_formula(source, point, *, eps_r=1.0, rtol=1e-9, point_sym=None, params=None):
    """E_sym/V_sym at ``point`` (numbers or ``point_sym``) equal E_num/V_num."""
    p_num = np.atleast_2d(np.asarray(point, float))
    p_sym = sympy.Matrix(point_sym if point_sym is not None
                         else [sympy.nsimplify(c) for c in point])
    eps_sym = sympy.nsimplify(eps_r) * EPS0_SYM
    params = {**source.params, **(params or {})}
    p_arg = None if point_sym is not None and any(
        isinstance(s, VarSymbol) for s in p_sym.free_symbols) else p_num[0]
    E_f = source.E_sym(p_sym, eps_sym, p_arg)
    V_f = source.V_sym(p_sym, eps_sym, p_arg)
    assert E_f is not None, "expected an E formula"
    eps = eps_r * EPS0
    assert rel_err(formula_number(E_f, params), source.E_num(p_num, eps)[0]) <= rtol
    if V_f is not None:
        v_num = source.V_num(p_num, eps)[0]
        v_f = formula_number(V_f, params)
        assert abs(v_f - v_num) <= rtol * max(abs(v_num), 1e-300)
    return E_f, V_f


def check_total_charge(source, expected, *, rtol=1e-9):
    q = source.total_charge()
    assert abs(float(q) - expected) <= rtol * max(abs(expected), 1e-300)
    return q
