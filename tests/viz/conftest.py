"""Skip rendering tests when manim, ffmpeg, LaTeX or OpenGL is missing; shared fixtures."""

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


def _opengl_problem() -> str | None:
    """Why no off-screen OpenGL context can be created, or None when one can."""
    try:
        import moderngl

        ctx = moderngl.create_standalone_context()
        ctx.release()
    except Exception as err:  # any failure means: no OpenGL for these tests
        return f"no OpenGL context: {err}"
    return None


def pytest_collection_modifyitems(config, items):
    if MISSING:
        skip = pytest.mark.skip(reason=f"rendering tools missing: {', '.join(MISSING)}")
        for item in items:
            if "viz" in item.keywords:
                item.add_marker(skip)
    if any("opengl" in item.keywords for item in items):
        problem = _opengl_problem()
        if problem:
            skip = pytest.mark.skip(reason=problem)
            for item in items:
                if "opengl" in item.keywords:
                    item.add_marker(skip)


@pytest.fixture
def media_dir(tmp_path):
    """Render into a temporary media directory, not the repository's media/."""
    from manim import tempconfig

    with tempconfig({"media_dir": str(tmp_path / "media"), "quality": "low_quality",
                     "disable_caching": True, "verbosity": "WARNING"}):
        yield tmp_path / "media"


class FakeWindow:
    """A stand-in for Manim's window in ``View.window()`` tests; the scene renders off-screen.

    Closes itself after ``frames`` frames; ``actions[n](scene)`` runs after frame n."""

    def __init__(self, renderer, frames=3, actions=None):
        self.renderer, self.frames, self.actions = renderer, frames, actions or {}
        self.count, self.destroyed = 0, False

    @property
    def is_closing(self):
        return self.count >= self.frames

    def swap_buffers(self):
        self.count += 1
        action = self.actions.get(self.count)
        if action is not None:
            action(self.renderer.scene)

    def destroy(self):
        self.destroyed = True


@pytest.fixture
def fake_window(monkeypatch):
    """Install a stand-in window; returns a function that sets its frames and actions and
    gives back the list of windows created."""
    made = []

    def install(frames=3, actions=None):
        def factory(renderer):
            window = FakeWindow(renderer, frames, actions)
            made.append(window)
            return window

        import fieldlab.viz.window as win

        monkeypatch.setattr(win, "_window_factory", factory)
        return made

    install()
    return install
