"""Calculations never import manim or moderngl (design D2, task 9.1; interactive-window)."""

import subprocess
import sys

SCRIPT = """
import sys
from fieldlab import PointCharge, Ring, System
s = System()
s.add(PointCharge(20e-12, at=(-0.2, 0, 0)))
ring = s.add(Ring(0.05, Q=1e-9))
q3 = s.add(PointCharge(-50e-12, at=(0, 0.4, 0)))
print(s.E(at=(0, 0.1, 0)), s.V(at=(0, 0.1, 0)), s.force_on(q3), s.force_on(ring))
assert "manim" not in sys.modules, "fieldlab imported manim"
assert "moderngl" not in sys.modules, "fieldlab imported moderngl"
"""


def test_calculations_do_not_import_manim():
    out = subprocess.run([sys.executable, "-c", SCRIPT], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert "F = " in out.stdout
