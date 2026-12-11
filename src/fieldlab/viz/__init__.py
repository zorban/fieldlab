"""Rendering layer (Manim CE).

Nothing in :mod:`fieldlab` imports this package; calculations work without manim.
Install the rendering extra with::

    pip install "fieldlab[viz] @ git+https://github.com/zorban/fieldlab"
"""

from __future__ import annotations

import importlib
import os
import sys
import tempfile
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from types import ModuleType

from fieldlab.tinytex import use_tinytex

INSTALL_HINT = 'pip install "fieldlab[viz] @ git+https://github.com/zorban/fieldlab"'


class ManimMissingError(ImportError):
    """Raised when a drawing feature is used but Manim CE is not installed."""


def require_manim() -> ModuleType:
    """Import and return manim, or raise :class:`ManimMissingError` with install instructions.

    Also makes the installer's TinyTeX visible to manim, which looks for ``latex`` on PATH.
    """
    use_tinytex()
    try:
        return importlib.import_module("manim")
    except ImportError as exc:
        raise ManimMissingError(
            "Drawing needs Manim Community Edition, which is not installed.\n"
            f"Install FieldLab with the rendering extra:\n    {INSTALL_HINT}\n"
            "Then run `python -m fieldlab.doctor --viz` to check LaTeX."
        ) from exc


def temporary_root(platform: str = sys.platform, env: Mapping[str, str] = os.environ) -> Path:
    """Where LaTeX can work: the system's folder for temporary files, if LaTeX can read its name.

    On Windows that folder is inside the user's own, and its name can be a problem in two ways:

    * a long user name is given as ``RUNNER~1``, and LaTeX reads ``~`` as a space: the full name
      is used instead;
    * ``dvisvgm`` cannot open files under a name with letters such as đ: ProgramData, where every
      user may make folders, is used instead.
    """
    root = Path(tempfile.gettempdir()).resolve()
    if platform == "win32" and not str(root).isascii() and env.get("ProgramData"):
        return Path(env["ProgramData"])
    return root


@contextmanager
def render_folder() -> Iterator[Path]:
    """A temporary folder for manim's files, with a name that LaTeX can read."""
    with tempfile.TemporaryDirectory(prefix="fieldlab_", dir=temporary_root()) as tmp:
        yield Path(tmp)
