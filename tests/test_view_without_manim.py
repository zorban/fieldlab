"""System.view() without manim names the viz extra (system-view spec)."""

import subprocess
import sys

SCRIPT = """
import sys
sys.modules["manim"] = None          # as if the viz extra were not installed
from fieldlab import PointCharge, System
s = System()
s.add(PointCharge(1e-9))
try:
    s.view()
except ImportError as err:
    print("ERROR:", err)
else:
    print("no error")
"""


def test_view_without_manim_names_the_extra():
    out = subprocess.run([sys.executable, "-c", SCRIPT], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert "ERROR:" in out.stdout and "fieldlab[viz]" in out.stdout
    assert "python -m fieldlab.doctor --viz" in out.stdout
