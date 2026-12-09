"""The interactive window: ``View.window()`` (interactive-window design D2–D5).

The view's scene is built under Manim's OpenGL renderer with a live window, and FieldLab runs its
own loop instead of Manim's ``interactive_embed()``: it needs no file watcher and no terminal on
stdin, and FieldLab decides whether to open a prompt next to the window. All OpenGL work runs on
the calling thread; the optional IPython prompt runs on a daemon thread and talks to the loop
through a queue.
"""

from __future__ import annotations

import os
import queue
import sys
import threading
import time

import numpy as np

from fieldlab.errors import DisplayError, InvalidInputError

FRAME_SECONDS = 1 / 60
ZOOM_PER_NOTCH = 0.9          # cross-section: one scroll notch up shows 90 % of the width
IPYTHON_HINT = "fieldlab: install IPython for a prompt next to the window: pip install ipython"
SUGGESTION = 'Use view.show() for a picture or view.render("slika.png") to save one instead.'
WINDOW_TITLE = "FieldLab"

# Test seam: a callable ``(renderer) -> window`` that replaces Manim's window. The stand-in needs
# ``is_closing``, ``swap_buffers()`` and ``destroy()``; the scene is then rendered off-screen.
_window_factory = None


# -- checks before anything opens ------------------------------------------------------------------
def check_prompt(prompt) -> None:
    if prompt is not None and not isinstance(prompt, bool):
        raise InvalidInputError(f"prompt must be True, False or None; got {prompt!r}")


def check_display() -> None:
    """On Linux (and WSL) a window needs an X11 or Wayland display."""
    if not sys.platform.startswith("linux"):
        return
    if os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"):
        return
    raise DisplayError(
        "view.window() needs a graphical display, but neither DISPLAY nor WAYLAND_DISPLAY is "
        f"set (for example over SSH, on a server or in WSL without a desktop). {SUGGESTION}"
    )


def want_prompt(prompt: bool | None) -> bool:
    """Whether to open a prompt next to the window (design D4)."""
    if prompt is not None:
        return prompt
    from fieldlab.viz.view import _in_jupyter

    if _in_jupyter():
        return False
    try:
        return sys.stdin.isatty() and sys.stdout.isatty()
    except (AttributeError, ValueError):   # replaced or closed streams
        return False


# -- the session shared by the loop and the prompt -------------------------------------------------
class _Session:
    """Commands from the prompt thread to the loop thread."""

    def __init__(self):
        self.commands: queue.Queue = queue.Queue()
        self.quit = threading.Event()
        self.ended = threading.Event()

    def refresh(self) -> None:
        """Redraw the window from the current system and view, and wait until it is drawn."""
        if self.ended.is_set():
            print("fieldlab: the window is closed", file=sys.stderr)
            return
        done = threading.Event()
        result: dict = {}
        self.commands.put(("refresh", done, result))
        while not done.wait(0.05):
            if self.ended.is_set():
                return
        if "error" in result:
            raise result["error"]

    def close(self) -> None:
        """Close the window."""
        self.quit.set()


# -- camera ----------------------------------------------------------------------------------------
def camera_state(camera):
    """Everything that places the OpenGL camera: frame (centre and size), angles, matrix."""
    return (camera.points.copy(), np.array(camera.euler_angles, dtype=float),
            camera.model_matrix.copy())


def restore_camera(camera, state) -> None:
    points, euler, matrix = state
    camera.points = points.copy()
    camera.euler_angles = euler.copy()
    camera.refresh_rotation_matrix()
    camera.model_matrix = matrix.copy()


#: The window's keys that turn a part of the picture off and on, and the view's switch for it.
_KEY_SWITCHES = {ord("a"): "axes", ord("l"): "legend", ord("n"): "labels",
                 ord("t"): "show_title"}


# -- the scene -------------------------------------------------------------------------------------
def _window_scene_class(view, session: _Session, on_start):
    from fieldlab.viz import require_manim
    from fieldlab.viz.scene import _Builder, build_scene_class

    m = require_manim()
    three_d = view.plane is None
    base = build_scene_class(view)

    class WindowScene(base):
        animate_layers = False

        def construct(self):
            super().construct()
            self.quit_interaction = False
            self.fieldlab_session = session
            self.fieldlab_pan = np.zeros(3)
            self.fieldlab_start = camera_state(self.camera)
            on_start(self)
            _loop(self, session, self._refresh)

        def _refresh(self):
            computed = view.compute()
            kept = camera_state(self.camera)
            self.remove(*self.mobjects)
            self.fieldlab_view = computed
            _Builder(m, computed, self, three_d).build(animate=False, set_camera=False)
            restore_camera(self.camera, kept)
            pan, self.fieldlab_pan = self.fieldlab_pan, np.zeros(3)
            self._move_content(pan)

        def on_key_press(self, symbol, modifiers):
            if symbol == ord("r"):
                restore_camera(self.camera, self.fieldlab_start)
                self.camera_target = np.zeros(3, dtype=np.float32)
                self._move_content(-self.fieldlab_pan)
                return
            switch = _KEY_SWITCHES.get(symbol)
            if switch is not None:
                self._toggle(switch)
                return
            super().on_key_press(symbol, modifiers)

        def _toggle(self, name):
            """Turn ``view.axes``, ``view.legend``, ``view.labels`` or ``view.show_title`` off
            or on and redraw (optional-axes D3, legend-toggle D2, labels-toggle D2, title-toggle
            D2), so the prompt, a later refresh() and show() agree with the window."""
            before = getattr(view, name)
            setattr(view, name, not before)
            try:
                self._refresh()
            except Exception as err:    # the scene stays as it was
                setattr(view, name, before)
                print(f"FieldLab: the window could not be redrawn: {err}", file=sys.stderr)

        def _move_content(self, shift):
            """Move everything but the title and legend (3D panning, see on_mouse_drag)."""
            if not np.any(shift):
                return
            parts = self.fieldlab_parts
            overlay = {id(o) for o in (parts["title"], parts["legend"]) if o is not None}
            for mob in self.mobjects:
                if id(mob) not in overlay:
                    mob.shift(shift)
            labels = [*parts["axis_labels"], *parts["ticks"], *parts["body_labels"],
                      *(lab for _, labs in parts["layers"] for lab in labs)]
            for label in labels:    # their screen position is computed from this centre
                label.fix_orientation()
                label.depth_test = False
            self.fieldlab_pan = self.fieldlab_pan + shift

        def _zoom(self, offset, about):
            pixel_shape = self.renderer.get_pixel_shape()
            if pixel_shape is None or not offset[1]:
                return
            # the window divides the scroll by the window height; one notch is one step
            notches = offset[1] * pixel_shape[1] / 2
            self.camera.scale(ZOOM_PER_NOTCH ** notches, about_point=about)

        if three_d:
            def on_mouse_drag(self, point, d_point, buttons, modifiers):
                if buttons == 1:            # Manim turns the camera around the scene
                    super().on_mouse_drag(point, d_point, buttons, modifiers)
                    return
                # Middle or right button: move the scene with the mouse. Manim moves the camera
                # instead, but its shader draws fixed-orientation labels as if the camera
                # stayed at the origin, so names would drift away from their charges.
                width, height = self.camera.get_shape()
                screen = np.array([d_point[0] * width / 2, d_point[1] * height / 2, 0.0])
                self._move_content(np.asarray(self.camera.inverse_rotation_matrix).T @ screen)

            def on_mouse_scroll(self, point, offset):
                # about the centre, for the same reason as above (Manim zooms ~0.6 % a notch)
                self._zoom(offset, self.camera.get_center())
        else:
            def on_mouse_drag(self, point, d_point, buttons, modifiers):
                # the plane stays face-on: only move, never turn. d_point is in [-2, 2] per
                # window size, so the plane follows the mouse at any zoom
                width, height = self.camera.get_shape()
                self.camera.shift(-np.array([d_point[0] * width / 2,
                                             d_point[1] * height / 2, 0.0]))

            def on_mouse_scroll(self, point, offset):
                # Manim maps pixels to space at the unzoomed scale; correct for the zoom
                center = self.camera.get_center()
                height = self.camera.get_shape()[1]
                under_mouse = center + (np.asarray(point) - center) * height / m.config.frame_height
                self._zoom(offset, under_mouse)

    WindowScene.__name__ = "FieldLabWindow"
    return WindowScene


def _loop(scene, session: _Session, refresh) -> None:
    """Draw frames until the window closes, ``q`` is pressed or the prompt asks to quit."""
    window = scene.renderer.window
    last = time.time()
    try:
        while not (window.is_closing or scene.quit_interaction or session.quit.is_set()):
            try:
                command, done, result = session.commands.get_nowait()
            except queue.Empty:
                pass
            else:
                if command == "refresh":
                    try:
                        refresh()
                    except Exception as err:   # shown in the prompt; the window stays open
                        result["error"] = err
                    done.set()
                continue
            now = time.time()
            dt, last = now - last, now
            scene.renderer.animation_start_time = 0
            scene.renderer.render(scene, dt, scene.moving_mobjects)
            scene.update_mobjects(dt)
            pause = FRAME_SECONDS - (time.time() - now)
            if pause > 0:
                time.sleep(pause)
    finally:
        session.ended.set()


# -- the prompt ------------------------------------------------------------------------------------
class _Prompt:
    """IPython's embedded shell on a daemon thread (design D4)."""

    def __init__(self, namespace: dict, session: _Session):
        self.namespace, self.session = namespace, session
        self.shell = None
        self.thread = None

    def start(self) -> bool:
        self.shell = _new_shell()
        if self.shell is None:
            print(IPYTHON_HINT, file=sys.stderr)
            return False
        self.thread = threading.Thread(target=self._run, name="fieldlab-prompt", daemon=True)
        self.thread.start()
        return True

    def _run(self):
        try:
            self.shell(local_ns=self.namespace, header=_banner())
        finally:
            self.session.quit.set()

    def stop(self) -> None:
        """End the shell if the window closed first, and wait for its thread."""
        if self.thread is None:
            return
        app = getattr(getattr(self.shell, "pt_app", None), "app", None)
        if self.thread.is_alive() and app is not None:
            try:
                app.exit(exception=EOFError)
            except Exception:   # the application already ended
                pass
        self.thread.join(timeout=5)


def _new_shell():
    """IPython's embedded terminal shell, or ``None`` when IPython is not installed."""
    try:
        from IPython import get_ipython
        from IPython.terminal.embed import InteractiveShellEmbed
        from traitlets.config import Config
    except ImportError:
        return None
    from sqlite3 import connect

    cfg = Config()
    cfg.TerminalInteractiveShell.confirm_exit = False
    if get_ipython() is None:
        shell = InteractiveShellEmbed.instance(config=cfg)
    else:
        shell = InteractiveShellEmbed(config=cfg)
    history = shell.history_manager
    if history is not None and str(history.hist_file) != ":memory:":
        # the shell runs on another thread than the one that opened the history database
        history.db = connect(history.hist_file, check_same_thread=False)
    return shell


def _banner() -> str:
    return ("FieldLab: the window is open. Your variables and `view` are here. Change them, or "
            'add and remove layers (view.field_lines(), view.remove("field_lines"), '
            "view.clear()), then refresh() redraws the window. view.axes = False, "
            "view.legend = False, view.labels = False and view.show_title = False (or the keys "
            "a, l, n and t in the window) hide the axes, the legend, the names and the title. "
            "exit() closes it.")


# -- entry point -----------------------------------------------------------------------------------
def run(view, prompt: bool | None, namespace: dict) -> None:
    """Open ``view`` in a window and return when it is closed (``View.window``)."""
    check_prompt(prompt)
    check_display()
    import tempfile

    from fieldlab.viz import require_manim

    m = require_manim()
    session = _Session()
    namespace = dict(namespace)
    namespace.update(view=view, refresh=session.refresh, close=session.close)
    shell = _Prompt(namespace, session) if want_prompt(prompt) else None
    factory = _window_factory

    def on_start(scene):
        if shell is not None:
            shell.start()

    scene_cls = _window_scene_class(view, session, on_start)
    with tempfile.TemporaryDirectory(prefix="fieldlab_") as tmp:
        options = {
            "renderer": "opengl", "live_preview": factory is None, "format": "none",
            "preview": False, "quality": "medium_quality", "disable_caching": True,
            "progress_bar": "none", "verbosity": "WARNING", "media_dir": tmp,
            "write_to_movie": False, "save_last_frame": False,
        }
        with m.tempconfig(options):
            scene = None
            try:
                try:
                    scene = scene_cls()
                    if factory is not None:
                        scene.renderer.window = factory(scene.renderer)
                    else:
                        scene.renderer.window.title = WINDOW_TITLE
                except Exception as err:
                    raise DisplayError(f"The window could not be opened ({err}). {SUGGESTION}") \
                        from err
                scene.render()
            finally:
                if shell is not None:
                    shell.stop()
                if scene is not None:
                    _close(scene.renderer)


def _close(renderer) -> None:
    """Destroy the window and free the OpenGL context (Manim keeps both alive otherwise)."""
    window = getattr(renderer, "window", None)
    context = getattr(renderer, "context", None)
    if window is not None:
        try:
            window.destroy()
        except Exception:   # already gone
            pass
        renderer.window = None
    if context is not None:
        try:
            context.release()
        except Exception:   # released with the window
            pass
