"""Rendering layer (Manim CE).

Nothing in :mod:`fieldlab` imports this package; calculations work without manim.
Install the rendering extra with::

    pip install "fieldlab[viz] @ git+https://github.com/zorban/fieldlab"
"""

from __future__ import annotations

import importlib
import tempfile
from collections.abc import Iterator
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


@contextmanager
def render_folder() -> Iterator[Path]:
    """A temporary folder for manim's files, under its full name.

    Windows gives this folder as ``C:\\Users\\RUNNER~1\\...`` when the user's name
    is long or has spaces. LaTeX reads ``~`` as a space and does not find its input there.
    """
    with tempfile.TemporaryDirectory(prefix="fieldlab_") as tmp:
        yield Path(tmp).resolve()
