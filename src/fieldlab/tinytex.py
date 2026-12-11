"""Find TinyTeX, the small LaTeX that FieldLab's installer sets up.

TinyTeX lives in the user's home folder and is usually not on PATH, so ``use_tinytex()`` puts it
there for the current process. Only a TinyTeX with the packages Manim needs is used: one that R
installed for itself must not replace a full LaTeX that works.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Mapping
from pathlib import Path

#: What Manim needs beyond TinyTeX's standard bundle: a package and a program.
STANDALONE = Path("texmf-dist/tex/latex/standalone/standalone.cls")
DVISVGM = ("dvisvgm", "dvisvgm.exe")


def default_folders(
    platform: str = sys.platform,
    env: Mapping[str, str] = os.environ,
    home: Path | None = None,
) -> list[Path]:
    """The folders where TinyTeX's own installer puts it on this system."""
    home = Path.home() if home is None else home
    if platform == "win32":
        bases = [env.get("APPDATA"), env.get("ProgramData")]
        return [Path(base) / "TinyTeX" for base in bases if base]
    if platform == "darwin":
        return [home / "Library" / "TinyTeX"]
    return [home / ".TinyTeX"]


def find_programs(folder: Path) -> Path | None:
    """The folder with ``latex`` and ``dvisvgm`` of a TinyTeX that Manim can use, or None."""
    if not (folder / STANDALONE).is_file():
        return None
    for programs in sorted(folder.glob("bin/*")):
        if any((programs / name).exists() for name in DVISVGM):
            return programs
    return None


def use_tinytex(folders: list[Path] | None = None) -> Path | None:
    """Put a usable TinyTeX first on this process's PATH; return its programs' folder, or None."""
    for folder in default_folders() if folders is None else folders:
        programs = find_programs(folder)
        if programs is not None:
            path = os.environ.get("PATH", "")
            if str(programs) not in path.split(os.pathsep):
                os.environ["PATH"] = os.pathsep.join(filter(None, [str(programs), path]))
            return programs
    return None
