"""Time-limited symbolic integration in a worker process (design D17).

sympy cannot be interrupted from a thread, and ``signal.alarm`` does not exist on Windows, so
integrals run in a separate process that is killed when it takes longer than
:data:`fieldlab.settings.formula_time_limit`. The worker is started on first use and reused.
Results are cached, so asking again in a notebook is immediate.

On Windows and macOS the worker is started with "spawn", which re-imports the user's script:
scripts must keep their code under ``if __name__ == "__main__":``. If the worker cannot start,
:func:`integrate` returns None and results fall back to numeric only.

In a web browser there are no processes. There the integral runs in this one, and a profiling hook,
which Python calls at every function call, stops it at the time limit (fieldlab-online design D9).
"""

from __future__ import annotations

import atexit
import contextlib
import multiprocessing as mp
import sys
import time
from multiprocessing.connection import Connection

import sympy

from fieldlab import settings

_cache: dict[tuple[str, str], sympy.Expr | None] = {}
#: Whether Python can start processes here (not in a web browser).
HAS_PROCESSES = sys.platform != "emscripten"
_STARTUP_TIMEOUT = 60.0  # seconds a fresh worker may take to import sympy before we give up


def _integrate_here(expr, limits):
    """Run in the worker: manual integration first, then the full algorithm. A matrix is
    integrated element by element."""
    if isinstance(expr, sympy.MatrixBase):
        parts = [_integrate_here(e, limits) for e in expr]
        if any(p is None for p in parts):
            return None
        return sympy.ImmutableMatrix(expr.rows, expr.cols, parts)
    for kwargs in ({"manual": True}, {}):
        try:
            result = sympy.integrate(expr, *limits, conds="none", **kwargs)
        except Exception:
            continue
        if not result.has(sympy.Integral):
            return result
    return None


class _TooSlow(BaseException):
    """Stops an integral in this process; not an Exception, which sympy would catch."""


def _integrate_until(deadline: float, expr, limits):
    """:func:`_integrate_here`, stopped with :class:`_TooSlow` at ``deadline``."""
    def hook(frame, event, arg):
        if time.monotonic() > deadline:
            raise _TooSlow

    before = sys.getprofile()
    sys.setprofile(hook)
    try:
        return _integrate_here(expr, limits)
    finally:
        sys.setprofile(before)


def _serve(conn: Connection) -> None:
    conn.send("ready")
    while True:
        try:
            job = conn.recv()
        except EOFError:
            return
        if job is None:
            return
        expr, limits = job
        try:
            conn.send(("ok", _integrate_here(expr, limits)))
        except Exception:
            conn.send(("ok", None))


class _Worker:
    def __init__(self) -> None:
        ctx = mp.get_context("spawn")
        self.conn, child = ctx.Pipe()
        self.process = ctx.Process(target=_serve, args=(child,), daemon=True,
                                   name="fieldlab-symint")
        self.process.start()
        child.close()
        self.started = time.monotonic()
        self.ready = False

    @property
    def pid(self) -> int | None:
        return self.process.pid

    def wait_ready(self, deadline: float) -> bool:
        if self.ready:
            return True
        remaining = max(0.0, deadline - time.monotonic())
        if self.conn.poll(remaining):
            self.ready = self.conn.recv() == "ready"
        return self.ready

    def kill(self) -> None:
        self.process.kill()
        self.process.join(timeout=5)
        self.conn.close()


_worker: _Worker | None = None


def _get_worker() -> _Worker | None:
    global _worker
    if _worker is not None and not _worker.process.is_alive():
        _worker = None
    if _worker is None:
        try:
            _worker = _Worker()
        except Exception:
            return None
    return _worker


def worker_pid() -> int | None:
    """PID of the current worker process, or None (for tests)."""
    return _worker.pid if _worker is not None else None


def shutdown() -> None:
    """Stop the worker process (it is also stopped when Python exits)."""
    global _worker
    if _worker is not None:
        _worker.kill()
        _worker = None


atexit.register(shutdown)


def clear_cache() -> None:
    _cache.clear()


_deadline: float | None = None


@contextlib.contextmanager
def time_budget(timeout: float | None = None):
    """Share one time limit among all :func:`integrate` calls inside the block (one formula may
    need several integrals). Nested blocks keep the outer, earlier deadline."""
    global _deadline
    timeout = settings.formula_time_limit if timeout is None else timeout
    outer = _deadline
    mine = time.monotonic() + timeout
    _deadline = mine if outer is None else min(outer, mine)
    try:
        yield
    finally:
        _deadline = outer


def integrate(expr, *limits, timeout: float | None = None) -> sympy.Expr | None:
    """Integrate ``expr`` over ``limits`` (as for ``sympy.integrate``) within a time limit.

    Returns the result, or None when sympy fails, leaves an unevaluated ``Integral``, or takes
    longer than ``timeout`` (default: :data:`fieldlab.settings.formula_time_limit`). The time
    limit counts from the call, including starting the worker the first time.
    """
    timeout = settings.formula_time_limit if timeout is None else timeout
    key = (sympy.srepr(expr), sympy.srepr(limits))
    if key in _cache:
        return _cache[key]

    deadline = time.monotonic() + timeout
    if _deadline is not None:
        deadline = min(deadline, _deadline)
    if deadline <= time.monotonic():
        return None
    if not HAS_PROCESSES:
        try:
            _cache[key] = _integrate_until(deadline, expr, limits)
        except _TooSlow:
            return None
        return _cache[key]
    worker = _get_worker()
    if worker is None:
        return None
    if not worker.wait_ready(deadline):
        # Still importing sympy: keep it for next time, unless it is clearly stuck.
        if time.monotonic() - worker.started > _STARTUP_TIMEOUT:
            shutdown()
        return None

    try:
        worker.conn.send((expr, limits))
    except Exception:
        shutdown()
        return None
    if worker.conn.poll(max(0.0, deadline - time.monotonic())):
        try:
            _, result = worker.conn.recv()
        except EOFError:
            shutdown()
            return None
        _cache[key] = result
        return result

    # Too slow: kill it; the next call starts a fresh worker.
    shutdown()
    return None
