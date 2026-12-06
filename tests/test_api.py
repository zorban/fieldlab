"""Public API: exports, docstring examples, and the idea.md sketch (task 8.6)."""

import contextlib
import importlib.util
import inspect
import io
import pydoc
import re
import sys
import textwrap
from pathlib import Path

import pytest

import fieldlab
from fieldlab import settings

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ["PointCharge", "LineSegment", "InfiniteLine", "Ring", "Arc", "Disc", "Strip",
           "SphereSurface", "Ball"]
PUBLIC_CLASSES = [n for n in fieldlab.__all__ if inspect.isclass(getattr(fieldlab, n))]


def _run(code: str) -> str:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(compile(code, "<example>", "exec"), {"__name__": "example"})
    return out.getvalue()


def _example(obj) -> str:
    """The literal block after ``Example...::`` in a docstring."""
    doc = inspect.getdoc(obj) or ""
    match = re.search(r"Example[^\n]*::\n\n((?:(?: {4}.*)?\n)+)", doc + "\n")
    assert match, f"{obj.__name__} has no Example:: block"
    return textwrap.dedent(match.group(1))


def test_exports():
    for name in ["System", *SOURCES, "Param", "Var", "sqrt", "sin", "cos", "tan", "atan", "exp",
                 "log", "pi", "FieldLabError", "InvalidInputError", "SingularPointError",
                 "ReferenceRequiredError", "NotSupportedError"]:
        assert name in fieldlab.__all__ and hasattr(fieldlab, name), name
    # coordinate symbols stay in fieldlab.coords, so they never shadow a student's x
    assert not any(hasattr(fieldlab, c) for c in ("x", "y", "z", "r", "theta", "phi"))


@pytest.mark.parametrize("name", [*PUBLIC_CLASSES, "Param", "Var"])
def test_docstring_example_runs(name, monkeypatch):
    monkeypatch.setattr(settings, "formula_time_limit", 60.0)
    if name == "DisplayError":
        # the example opens a window: run it where none can be opened, so it takes the error path
        if sys.platform != "linux" or importlib.util.find_spec("manim") is None:
            pytest.skip("needs Linux (no display is simulated) and manim")
        monkeypatch.delenv("DISPLAY", raising=False)
        monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    _run(_example(getattr(fieldlab, name)))


def test_math_helpers_have_docstrings():
    for name in ("sqrt", "sin", "cos", "tan", "atan", "exp", "log"):
        f = getattr(fieldlab, name)
        assert f.__name__ == name and "Param" in f.__doc__


def test_idea_problem_4_sketch_runs_as_written():
    text = (ROOT / "docs" / "idea.md").read_text(encoding="utf-8")
    block = text.split("**Book problem 4 (chapter 1)", 1)[1].split("```python\n", 1)[1]
    code = block.split("```", 1)[0]
    code = "\n".join(line for line in code.splitlines() if not line.startswith("view"))
    assert _run(code) == "F = (0, -8.04e-11, 0) N\n"


def test_help_shows_an_example():
    text = pydoc.render_doc(fieldlab.Strip, renderer=pydoc.plaintext)
    assert "Example" in text and "Strip(1 * nC / m**2, x=(-a, a), y=-h)" in text
