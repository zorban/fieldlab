"""Rendering commands fail helpfully when manim is missing (project-setup spec)."""

import subprocess
import sys

# Setting sys.modules["manim"] = None makes every `import manim` raise ImportError,
# exactly as if the viz extra were not installed.
HIDE_MANIM_AND_RUN_HELLO = (
    "import sys, runpy; sys.modules['manim'] = None; "
    "runpy.run_module('fieldlab.viz.hello', run_name='__main__')"
)


def test_hello_without_manim_exits_with_install_hint():
    out = subprocess.run([sys.executable, "-c", HIDE_MANIM_AND_RUN_HELLO],
                         capture_output=True, text=True)
    assert out.returncode != 0
    assert "fieldlab[viz]" in out.stderr
    assert "Traceback" not in out.stderr
