"""Independent reference: direct numeric Coulomb integrals over each body (design D13).

Deliberately shares no code with ``fieldlab``: it integrates Coulomb's law over the charge with
``scipy.integrate.quad_vec``, using the density as a plain Python function of named coordinates
(``x, y, z`` and the body's own ``s``, ``r``, ``theta``, ``phi``). Every function returns
``(E, V)`` at one point: ``E`` an array of 3 components [V/m], ``V`` a float [V].
For infinite bodies ``V`` is the difference ``V(P) - V(ref)``.

It is slow and simple on purpose; only tests use it.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.integrate import quad_vec

EPS0 = 8.8541878188e-12
TOL = dict(epsabs=0.0, epsrel=1e-11, limit=400)


def _k(eps_r: float) -> float:
    return 1.0 / (4.0 * math.pi * EPS0 * eps_r)


_ONLY_V = False


def _kernel(P, src, dq):
    """Field and potential (without k) of charge dq at src, evaluated at P: 4 components.
    Inside :func:`potential_only` the field part is skipped (it diverges on a charged surface,
    where the potential is still finite)."""
    d = P - src
    r = math.sqrt(d @ d)
    out = np.zeros(4)
    if not _ONLY_V:
        out[:3] = dq * d / r**3
    out[3] = dq / r
    return out


class potential_only:
    """``with potential_only(): ...`` integrates only V (for points on a charged surface)."""

    def __enter__(self):
        global _ONLY_V
        _ONLY_V = True

    def __exit__(self, *exc):
        global _ONLY_V
        _ONLY_V = False


def _split(res, k):
    res = np.asarray(res) * k
    return res[:3], float(res[3])


def _frame(normal, zero_direction=None):
    n = np.asarray(normal, float)
    n = n / np.linalg.norm(n)
    if zero_direction is None:
        base = np.array([1.0, 0, 0]) if np.linalg.norm(np.cross(n, [1, 0, 0])) > 1e-12 else \
            np.array([0, 1.0, 0])
    else:
        base = np.asarray(zero_direction, float)
    e0 = base - (base @ n) * n
    e0 /= np.linalg.norm(e0)
    return e0, np.cross(n, e0), n


def _uniform(value):
    return lambda **_: value


def point(Q, at, P, eps_r=1.0):
    d = np.asarray(P, float) - np.asarray(at, float)
    r = np.linalg.norm(d)
    k = _k(eps_r)
    return k * Q * d / r**3, k * Q / r


def segment(A, B, density, P, eps_r=1.0):
    """``density(x, y, z, s)``: line density at distance s from A."""
    A, B, P = (np.asarray(v, float) for v in (A, B, P))
    L = np.linalg.norm(B - A)
    u = (B - A) / L

    def f(s):
        q = A + s * u
        return _kernel(P, q, density(x=q[0], y=q[1], z=q[2], s=s))

    s_near = float(np.clip((P - A) @ u, 0, L))
    pts = [s_near] if 0 < s_near < L else None
    return _split(quad_vec(f, 0.0, L, points=pts, **TOL)[0], _k(eps_r))


def infinite_line(Q_prime, through, direction, P, ref, eps_r=1.0):
    """E at P and V(P) - V(ref) of an infinite uniform line, by integrating along it."""
    c, P, ref = (np.asarray(v, float) for v in (through, P, ref))
    u = np.asarray(direction, float)
    u = u / np.linalg.norm(u)

    def f(t):
        q = c + t * u
        kp = _kernel(P, q, Q_prime)
        kr = _kernel(ref, q, Q_prime)
        return np.concatenate([kp[:3], [kp[3] - kr[3]]])

    t0 = float((P - c) @ u)
    left = quad_vec(f, -np.inf, t0, **TOL)[0]
    right = quad_vec(f, t0, np.inf, **TOL)[0]
    return _split(left + right, _k(eps_r))


def arc(radius, phi1, phi2, density, P, center=(0, 0, 0), normal=(0, 0, 1),
        zero_direction=None, eps_r=1.0):
    """``density(phi, x, y, z)``: line density on a circular arc (ring: 0..2π)."""
    e0, e90, _ = _frame(normal, zero_direction)
    c, P = np.asarray(center, float), np.asarray(P, float)

    def f(phi):
        q = c + radius * (math.cos(phi) * e0 + math.sin(phi) * e90)
        return _kernel(P, q, density(phi=phi, x=q[0], y=q[1], z=q[2]) * radius)

    d = P - c
    phi_p = math.atan2(d @ e90, d @ e0) % (2 * math.pi)
    pts = [p for p in (phi_p, phi_p - 2 * math.pi, phi_p + 2 * math.pi) if phi1 < p < phi2]
    return _split(quad_vec(f, phi1, phi2, points=pts or None, **TOL)[0], _k(eps_r))


def ring(radius, density, P, **kw):
    return arc(radius, 0.0, 2 * math.pi, density, P, **kw)


def disc(radius, density, P, center=(0, 0, 0), normal=(0, 0, 1), zero_direction=None,
         eps_r=1.0):
    """``density(r, phi, x, y, z)``: surface density on a flat disc."""
    e0, e90, _ = _frame(normal, zero_direction)
    c, P = np.asarray(center, float), np.asarray(P, float)
    d = P - c
    rho_p = math.hypot(d @ e0, d @ e90)
    phi_p = math.atan2(d @ e90, d @ e0) % (2 * math.pi)

    def inner(r):
        def g(phi):
            q = c + r * (math.cos(phi) * e0 + math.sin(phi) * e90)
            return _kernel(P, q, density(r=r, phi=phi, x=q[0], y=q[1], z=q[2]) * r)

        pts = [phi_p] if 0 < phi_p < 2 * math.pi else None
        return quad_vec(g, 0.0, 2 * math.pi, points=pts, **TOL)[0]

    pts = [rho_p] if 0 < rho_p < radius else None
    return _split(quad_vec(inner, 0.0, radius, points=pts, **TOL)[0], _k(eps_r))


def strip(rho_s, axis_width, width, axis_plane, plane, P, ref, eps_r=1.0):
    """Very long strip: width along ``axis_width`` (0/1/2) from width[0] to width[1], in the
    plane ``coordinate[axis_plane] = plane``, infinitely long along the third axis.
    ``rho_s(u)``: density as a function of the width coordinate. Each width element is an
    infinite line charge (the length integral done analytically)."""
    P, ref = np.asarray(P, float), np.asarray(ref, float)
    length_axis = 3 - axis_width - axis_plane

    def f(u):
        q = np.zeros(3)
        q[axis_width], q[axis_plane] = u, plane
        dP, dR = P - q, ref - q
        dP[length_axis] = dR[length_axis] = 0.0
        rp2, rr2 = dP @ dP, dR @ dR
        lam = rho_s(u)
        # infinite line of density lam: E = lam/(2πε) ρ̂/ρ, V = -lam/(2πε) ln ρ  (times 4πε k)
        out = np.empty(4)
        out[:3] = 2 * lam * dP / rp2
        out[3] = -lam * (math.log(rp2) - math.log(rr2))
        return out

    pts = [P[axis_width]] if width[0] < P[axis_width] < width[1] else None
    return _split(quad_vec(f, width[0], width[1], points=pts, **TOL)[0], _k(eps_r))


def sphere_surface(radius, density, P, center=(0, 0, 0), axis=(0, 0, 1), zero_direction=None,
                   eps_r=1.0):
    """``density(theta, phi, x, y, z)``: surface density on a sphere (theta from the axis)."""
    e0, e90, n = _frame(axis, zero_direction)
    c, P = np.asarray(center, float), np.asarray(P, float)
    d = P - c
    rp = np.linalg.norm(d)
    theta_p = math.acos(np.clip((d @ n) / rp, -1, 1)) if rp > 0 else 0.0
    phi_p = math.atan2(d @ e90, d @ e0) % (2 * math.pi)

    def inner(theta):
        st, ct = math.sin(theta), math.cos(theta)

        def g(phi):
            q = c + radius * (st * math.cos(phi) * e0 + st * math.sin(phi) * e90 + ct * n)
            dq = density(theta=theta, phi=phi, x=q[0], y=q[1], z=q[2]) * radius**2 * st
            return _kernel(P, q, dq)

        pts = [phi_p] if 0 < phi_p < 2 * math.pi else None
        return quad_vec(g, 0.0, 2 * math.pi, points=pts, **TOL)[0]

    pts = [theta_p] if 0 < theta_p < math.pi else None
    return _split(quad_vec(inner, 0.0, math.pi, points=pts, **TOL)[0], _k(eps_r))


def ball(radius, density, P, center=(0, 0, 0), eps_r=1.0, epsrel=1e-9):
    """``density(r, theta, phi)``: volume density in a ball. Full 3D Coulomb integral in
    spherical coordinates (axis along z), with breakpoints at the point's own coordinates."""
    c, P = np.asarray(center, float), np.asarray(P, float)
    d = P - c
    rp = np.linalg.norm(d)
    theta_p = math.acos(np.clip(d[2] / rp, -1, 1)) if rp > 0 else 0.0
    phi_p = math.atan2(d[1], d[0]) % (2 * math.pi)
    tol = dict(epsabs=0.0, epsrel=epsrel, limit=400)

    def over_r(r):
        def over_theta(theta):
            st, ct = math.sin(theta), math.cos(theta)

            def g(phi):
                q = c + r * np.array([st * math.cos(phi), st * math.sin(phi), ct])
                return _kernel(P, q, density(r=r, theta=theta, phi=phi) * r**2 * st)

            pts = [phi_p] if 0 < phi_p < 2 * math.pi else None
            return quad_vec(g, 0.0, 2 * math.pi, points=pts, **tol)[0]

        pts = [theta_p] if 0 < theta_p < math.pi else None
        return quad_vec(over_theta, 0.0, math.pi, points=pts, **tol)[0]

    pts = [rp] if 0 < rp < radius else None
    return _split(quad_vec(over_r, 0.0, radius, points=pts, **tol)[0], _k(eps_r))


uniform = _uniform
