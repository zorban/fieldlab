"""Skip rendering tests when manim, ffmpeg or LaTeX is missing."""

import importlib.util
import shutil

import pytest

MISSING = [
    name
    for name, ok in (
        ("manim", importlib.util.find_spec("manim") is not None),
        ("ffmpeg", shutil.which("ffmpeg") is not None),
        ("latex", shutil.which("latex") is not None),
        ("dvisvgm", shutil.which("dvisvgm") is not None),
    )
    if not ok
]


def pytest_collection_modifyitems(config, items):
    if not MISSING:
        return
    skip = pytest.mark.skip(reason=f"rendering tools missing: {', '.join(MISSING)}")
    for item in items:
        if "viz" in item.keywords:
            item.add_marker(skip)


@pytest.fixture
def media_dir(tmp_path):
    """Render into a temporary media directory, not the repository's media/."""
    from manim import tempconfig

    with tempconfig({"media_dir": str(tmp_path / "media"), "quality": "low_quality",
                     "disable_caching": True, "verbosity": "WARNING"}):
        yield tmp_path / "media"
