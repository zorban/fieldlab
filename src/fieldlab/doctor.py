"""Environment check: ``python -m fieldlab.doctor [--viz]``.

Reports, one line per item, whether everything FieldLab needs is installed:

* core (needed for calculations): a supported Python, numpy, scipy, sympy;
* rendering (needed for drawing): manim, ffmpeg, LaTeX and dvisvgm.

Exit status: 1 when a core item is missing; with ``--viz`` also 1 when a rendering item is
missing; 0 otherwise. Missing rendering items without ``--viz`` are only warnings.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from importlib import metadata

INSTALL_VIZ = 'pip install "fieldlab[viz] @ git+https://github.com/zorban/fieldlab"'
GUIDE = "see docs/instalacija.md"

MIN_PYTHON = (3, 12)
#: Newest Python with prebuilt wheels for manim's compiled dependencies on Windows.
NEWEST_WHEEL_PYTHON = (3, 13)


@dataclass
class Check:
    item: str
    ok: bool
    core: bool
    detail: str  # version when ok, hint when not
    warn_only: bool = False  # ok, but worth a warning


def _package(name: str, version: Callable[[str], str], hint: str, core: bool) -> Check:
    try:
        return Check(name, True, core, version(name))
    except metadata.PackageNotFoundError:
        return Check(name, False, core, hint)


def _program(name: str, which: Callable[[str], str | None], hint: str) -> Check:
    path = which(name)
    return Check(name, path is not None, False, path or hint)


def run_checks(
    *,
    which: Callable[[str], str | None] = shutil.which,
    version: Callable[[str], str] = metadata.version,
    python_version: Sequence[int] = sys.version_info[:3],
) -> list[Check]:
    """Run all checks and return them in display order."""
    checks: list[Check] = []

    py = tuple(python_version[:3])
    py_text = ".".join(str(p) for p in py)
    if py[:2] < MIN_PYTHON:
        checks.append(Check("python", False, True,
                            f"Python {py_text} is too old; install Python 3.13 ({GUIDE})"))
    else:
        checks.append(Check("python", True, True, py_text))

    for name in ("numpy", "scipy", "sympy"):
        checks.append(_package(name, version, f"pip install {name}", core=True))

    manim = _package("manim", version, INSTALL_VIZ, core=False)
    checks.append(manim)
    if not manim.ok and py[:2] > NEWEST_WHEEL_PYTHON:
        checks[0].warn_only = True
        checks[0].detail += (
            f" (manim's dependencies may need compiling on Python {py[0]}.{py[1]};"
            " Python 3.13 is recommended)"
        )

    checks.append(_program("ffmpeg", which, f"install ffmpeg ({GUIDE})"))
    checks.append(_program("latex", which, f"install a LaTeX distribution ({GUIDE})"))
    checks.append(_program("dvisvgm", which,
                           f"dvisvgm comes with TeX Live / MiKTeX / MacTeX ({GUIDE})"))
    return checks


def format_check(check: Check, viz: bool) -> str:
    if check.ok:
        tag = "[WARN]" if check.warn_only else "[OK]"
    elif check.core or viz:
        tag = "[MISSING]"
    else:
        tag = "[WARN]"
    label = check.item if check.ok else f"{check.item} missing"
    return f"{tag:<10}{label} — {check.detail}"


def exit_code(checks: Sequence[Check], viz: bool) -> int:
    for check in checks:
        if not check.ok and (check.core or viz):
            return 1
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m fieldlab.doctor",
        description="Check that FieldLab and its tools are installed.",
    )
    parser.add_argument("--viz", action="store_true",
                        help="treat missing rendering tools (manim, ffmpeg, LaTeX) as errors")
    args = parser.parse_args(argv)

    checks = run_checks()
    print("FieldLab environment check")
    for check in checks:
        print(format_check(check, args.viz))
    code = exit_code(checks, args.viz)
    rendering_ok = all(c.ok for c in checks if not c.core)
    if code:
        print("\nSomething required is missing; fix the [MISSING] lines above.")
    elif rendering_ok:
        print("\nEverything is ready: calculations and rendering.")
    else:
        print("\nCalculations are ready. Rendering is not: fix the [WARN] lines to draw.")
    return code


if __name__ == "__main__":
    sys.exit(main())
