"""The package builds as a wheel and installs without manim (project-setup spec)."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

pytestmark = pytest.mark.slow


@pytest.mark.skipif(shutil.which("uv") is None, reason="uv is not installed")
def test_core_wheel_installs_without_manim(tmp_path):
    dist = tmp_path / "dist"
    subprocess.run(
        ["uv", "build", "--wheel", "--out-dir", str(dist)],
        cwd=ROOT, check=True, capture_output=True,
    )
    wheels = list(dist.glob("fieldlab-*.whl"))
    assert len(wheels) == 1

    venv = tmp_path / "venv"
    py = f"{sys.version_info.major}.{sys.version_info.minor}"
    subprocess.run(["uv", "venv", "--python", py, str(venv)], check=True, capture_output=True)
    python = venv / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    subprocess.run(
        ["uv", "pip", "install", "--python", str(python), str(wheels[0])],
        check=True, capture_output=True,
    )

    out = subprocess.run(
        [str(python), "-c",
         "import importlib.util, fieldlab; "
         "print(importlib.util.find_spec('manim') is None)"],
        check=True, capture_output=True, text=True,
    )
    assert out.stdout.strip() == "True"
