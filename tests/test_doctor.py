"""Environment check (project-setup spec: Environment check)."""

import subprocess
import sys
from importlib import metadata

from fieldlab import doctor

ALL_PROGRAMS = {"ffmpeg", "latex", "dvisvgm"}
ALL_PACKAGES = {"numpy", "scipy", "sympy", "manim"}


def fake_env(missing=(), python=(3, 13, 1)):
    missing = set(missing)

    def which(name):
        return None if name in missing else f"/usr/bin/{name}"

    def version(name):
        if name in missing:
            raise metadata.PackageNotFoundError(name)
        return "1.0"

    return dict(which=which, version=version, python_version=python)


def lines_and_code(viz=False, **env):
    checks = doctor.run_checks(**fake_env(**env))
    return [doctor.format_check(c, viz) for c in checks], doctor.exit_code(checks, viz)


def test_everything_present():
    lines, code = lines_and_code()
    assert code == 0
    assert len(lines) == 8
    assert all(line.startswith("[OK]") for line in lines)


def test_rendering_tools_missing_is_a_warning():
    lines, code = lines_and_code(missing={"manim"})
    assert code == 0
    manim_line = next(line for line in lines if "manim" in line)
    assert manim_line.startswith("[WARN]")
    assert "fieldlab[viz]" in manim_line


def test_rendering_tools_missing_with_viz_flag_fails():
    lines, code = lines_and_code(viz=True, missing={"manim"})
    assert code == 1
    assert any(line.startswith("[MISSING]") and "manim" in line for line in lines)


def test_core_item_missing_fails():
    lines, code = lines_and_code(missing={"scipy"})
    assert code == 1
    assert any(line.startswith("[MISSING]") and "scipy" in line for line in lines)


def test_old_python_fails():
    lines, code = lines_and_code(python=(3, 11, 9))
    assert code == 1
    assert lines[0].startswith("[MISSING]")


def test_python_314_without_manim_warns():
    lines, code = lines_and_code(python=(3, 14, 0), missing={"manim"})
    assert code == 0
    assert lines[0].startswith("[WARN]") and "3.13" in lines[0]


def test_each_missing_item_has_a_hint():
    lines, _ = lines_and_code(missing=ALL_PROGRAMS | {"manim"})
    for line in lines[4:]:
        assert " — " in line and line.split(" — ", 1)[1].strip()


def test_command_line_runs():
    out = subprocess.run([sys.executable, "-m", "fieldlab.doctor"],
                         capture_output=True, text=True)
    assert out.returncode == 0
    assert "numpy" in out.stdout
