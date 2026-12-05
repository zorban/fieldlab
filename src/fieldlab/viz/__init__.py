"""Rendering layer (Manim CE).

Nothing in :mod:`fieldlab` imports this package; calculations work without manim.
Install the rendering extra with::

    pip install "fieldlab[viz] @ git+https://github.com/zorban/fieldlab"
"""

from __future__ import annotations

import importlib
from types import ModuleType

INSTALL_HINT = 'pip install "fieldlab[viz] @ git+https://github.com/zorban/fieldlab"'


class ManimMissingError(ImportError):
    """Raised when a drawing feature is used but Manim CE is not installed."""


def require_manim() -> ModuleType:
    """Import and return manim, or raise :class:`ManimMissingError` with install instructions."""
    try:
        return importlib.import_module("manim")
    except ImportError as exc:
        raise ManimMissingError(
            "Drawing needs Manim Community Edition, which is not installed.\n"
            f"Install FieldLab with the rendering extra:\n    {INSTALL_HINT}\n"
            "Then run `python -m fieldlab.doctor --viz` to check ffmpeg and LaTeX."
        ) from exc
