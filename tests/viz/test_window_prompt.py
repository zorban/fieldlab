"""The prompt next to the window (interactive-window design D4).

IPython is not part of the dev environment: a stand-in shell replaces it here, and the real
prompt was checked in a pseudo-terminal (the change's task 4.4).
"""

import io
import sys
import threading

import pytest

import fieldlab.viz.view as view_module
import fieldlab.viz.window as win
from fieldlab import PointCharge, System
from fieldlab.units import cm, nC


def dipole():
    s = System()
    q1 = s.add(PointCharge(1 * nC, at=(-5 * cm, 0, 0), name="Q1"))
    s.add(PointCharge(-1 * nC, at=(5 * cm, 0, 0), name="Q2"))
    return s, q1, s.view(cross_section="z=0").field_lines()


# -- 4.1: when the prompt opens -------------------------------------------------------------------
class _Stream(io.StringIO):
    def __init__(self, tty):
        super().__init__()
        self.tty = tty

    def isatty(self):
        return self.tty


@pytest.mark.parametrize(
    ("prompt", "jupyter", "term_program", "stdin_tty", "stdout_tty", "expected"),
    [
        (None, False, None, True, True, True),          # a terminal
        (None, True, None, True, True, False),          # Jupyter
        (None, False, "vscode", True, True, True),      # VS Code's Run button or terminal
        (None, False, "iTerm.app", True, True, True),   # another terminal program
        (None, False, None, False, True, False),        # input piped in
        (None, False, None, True, False, False),        # output redirected
        (True, True, None, False, False, True),         # forced on
        (False, False, "vscode", True, True, False),    # forced off
    ],
)
def test_when_the_prompt_opens(monkeypatch, prompt, jupyter, term_program, stdin_tty,
                               stdout_tty, expected):
    monkeypatch.setattr(view_module, "_in_jupyter", lambda: jupyter)
    if term_program is None:
        monkeypatch.delenv("TERM_PROGRAM", raising=False)
    else:
        monkeypatch.setenv("TERM_PROGRAM", term_program)
    monkeypatch.setattr(sys, "stdin", _Stream(stdin_tty))
    monkeypatch.setattr(sys, "stdout", _Stream(stdout_tty))
    assert win.want_prompt(prompt) is expected


# -- 4.2: the prompt and the loop -----------------------------------------------------------------
class StubShell:
    """Stands in for IPython's InteractiveShellEmbed: runs ``script(namespace)`` on the prompt
    thread, then (with ``wait``) blocks until ``pt_app.app.exit`` is called."""

    def __init__(self, script=None, wait=False):
        self.script, self.wait = script, wait
        self.namespace, self.exit_exception, self.finished = None, None, False
        self.stopped = threading.Event()
        shell = self

        class App:
            def exit(self, exception=None):
                shell.exit_exception = exception
                shell.stopped.set()

        class PtApp:
            app = App()

        self.pt_app = PtApp()

    def __call__(self, local_ns, header=""):
        self.namespace = local_ns
        try:
            if self.script is not None:
                self.script(local_ns)
            if self.wait:
                assert self.stopped.wait(30), "the loop never stopped the shell"
        finally:
            self.finished = True


@pytest.mark.viz
@pytest.mark.opengl
def test_prompt_namespace_and_exit(fake_window, monkeypatch):
    s, q1, view = dipole()
    marker = "a local of the caller"  # noqa: F841 - looked up in the prompt's namespace
    shell = StubShell()
    monkeypatch.setattr(win, "_new_shell", lambda: shell)
    made = fake_window(frames=100_000)
    assert view.window(prompt=True) is None
    ns = shell.namespace
    assert ns["marker"] == "a local of the caller" and ns["s"] is s and ns["q1"] is q1
    assert ns["view"] is view and callable(ns["refresh"]) and callable(ns["close"])
    assert shell.finished
    assert made[0].count < 100_000       # the shell ending closed the window


@pytest.mark.viz
@pytest.mark.opengl
def test_refresh_from_the_prompt_waits_for_the_redraw(fake_window, monkeypatch):
    _, _, view = dipole()
    seen = {}
    made = fake_window(frames=100_000)

    def script(ns):
        scene = made[0].renderer.scene
        seen["before"] = len(scene.fieldlab_parts["layers"])
        ns["view"].equipotentials()
        ns["refresh"]()
        seen["after"] = len(scene.fieldlab_parts["layers"])   # already rebuilt

    shell = StubShell(script)
    monkeypatch.setattr(win, "_new_shell", lambda: shell)
    view.window(prompt=True)
    assert seen == {"before": 1, "after": 2}


@pytest.mark.viz
@pytest.mark.opengl
def test_refresh_error_reaches_the_prompt_and_the_window_stays(fake_window, monkeypatch):
    _, _, view = dipole()
    seen = {}
    made = fake_window(frames=100_000)

    def broken_compute():
        raise RuntimeError("the system cannot be drawn")

    def script(ns):
        ns["view"].compute = broken_compute
        try:
            ns["refresh"]()
        except RuntimeError as err:
            seen["error"] = str(err)
        seen["open"] = not made[0].is_closing
        seen["parts"] = made[0].renderer.scene.fieldlab_parts["bodies"] is not None

    monkeypatch.setattr(win, "_new_shell", lambda: StubShell(script))
    view.window(prompt=True)
    assert seen == {"error": "the system cannot be drawn", "open": True, "parts": True}


@pytest.mark.viz
@pytest.mark.opengl
def test_closing_the_window_stops_the_prompt(fake_window, monkeypatch):
    _, _, view = dipole()
    shell = StubShell(wait=True)
    monkeypatch.setattr(win, "_new_shell", lambda: shell)
    fake_window(frames=5)
    view.window(prompt=True)
    assert shell.exit_exception is EOFError and shell.finished


# -- 4.3: without IPython -------------------------------------------------------------------------
@pytest.mark.viz
@pytest.mark.opengl
def test_without_ipython_the_window_opens_alone(fake_window, monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, "IPython", None)
    _, _, view = dipole()
    made = fake_window(frames=3)
    assert view.window(prompt=True) is None
    assert made[0].count == 3
    err = capsys.readouterr().err
    assert err.strip() == win.IPYTHON_HINT
    assert "pip install ipython" in err
