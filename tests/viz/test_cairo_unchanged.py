"""The Cairo output of show() must not change when the scene builder learns OpenGL (design D1).

The PNG bytes are compared with hashes recorded in ``cairo_baseline.json``. Rendering is
deterministic on one machine, but fonts and library versions change the bytes, so the baseline
records the environment it was made in and the test is skipped elsewhere. To record a new
baseline (only when a change to the pictures is intended):

    FIELDLAB_UPDATE_BASELINE=1 uv run pytest tests/viz/test_cairo_unchanged.py
"""

import hashlib
import json
import os
import platform
import shutil
import subprocess
from pathlib import Path

import pytest

from fieldlab import PointCharge, System
from fieldlab.units import cm, m, nC, pC

pytestmark = pytest.mark.viz
BASELINE = Path(__file__).with_name("cairo_baseline.json")
A = 0.2 * m


def problem_4_3d(**options):
    s = System()
    s.add(PointCharge(20 * pC, at=(-A, 0, 0), name="Q1"))
    s.add(PointCharge(20 * pC, at=(A, 0, 0), name="Q2"))
    q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * A, 0), name="Q3"))
    return (s.view(**options).field_lines().forces(on=q3, components=True)
            .point((0, A, 0), "A"))


def dipole_section(**options):
    s = System()
    s.add(PointCharge(1 * nC, at=(-5 * cm, 0, 0), name="Q1"))
    s.add(PointCharge(-1 * nC, at=(5 * cm, 0, 0), name="Q2"))
    return (s.view(cross_section="z=0", **options).field_lines().equipotentials(labels=True)
            .field_vectors())


CASES = {"problem_4_3d": problem_4_3d, "dipole_section": dipole_section}


def environment() -> dict:
    import cairo
    import manim
    import manimpango

    font = "unknown"
    if shutil.which("fc-match"):
        font = subprocess.run(["fc-match", "-f", "%{file}", "sans-serif"], capture_output=True,
                              text=True, check=False).stdout
    return {"platform": f"{platform.system()} {platform.machine()}", "font": font,
            "manim": manim.__version__, "pycairo": cairo.version,
            "manimpango": manimpango.__version__}


def _hash(make, workdir: Path, monkeypatch) -> str:
    monkeypatch.chdir(workdir)
    return hashlib.sha256(make().show(open=False).read_bytes()).hexdigest()


def test_show_images_are_unchanged(tmp_path, monkeypatch):
    from fieldlab.viz import view as view_module

    monkeypatch.setattr(view_module, "_in_jupyter", lambda: False)
    hashes = {name: _hash(make, tmp_path, monkeypatch) for name, make in CASES.items()}
    if os.environ.get("FIELDLAB_UPDATE_BASELINE"):
        BASELINE.write_text(json.dumps({"environment": environment(), "sha256": hashes},
                                       indent=2) + "\n")
        pytest.skip("baseline recorded")
    if not BASELINE.exists():
        pytest.skip("no Cairo baseline recorded (see the module docstring)")
    recorded = json.loads(BASELINE.read_text())
    if recorded["environment"] != environment():
        pytest.skip("Cairo baseline was recorded in another environment")
    assert hashes == recorded["sha256"]
