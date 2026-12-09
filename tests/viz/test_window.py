"""View.window() with a stand-in for Manim's window (interactive-window design D2, D3, D5, D6).

The stand-in (``fake_window`` in conftest.py) counts frames, runs scripted actions inside the loop
(simulated mouse and key events), and closes itself; the scene is rendered off-screen. The real
window was checked by hand (the change's tasks 3.5 and 4.4).
"""

import hashlib
import os
import re
import sys
import threading

import numpy as np
import pytest

import fieldlab.viz.window as win
from fieldlab import DisplayError, InvalidInputError, PointCharge, System
from fieldlab.units import cm, m, nC, pC

pytestmark = [pytest.mark.viz, pytest.mark.opengl]
A = 0.2 * m


def problem_4():
    s = System()
    s.add(PointCharge(20 * pC, at=(-A, 0, 0), name="Q1"))
    s.add(PointCharge(20 * pC, at=(A, 0, 0), name="Q2"))
    q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * A, 0), name="Q3"))
    return s, q3, s.view().field_lines().forces(on=q3)


def dipole_section():
    s = System()
    s.add(PointCharge(1 * nC, at=(-5 * cm, 0, 0), name="Q1"))
    s.add(PointCharge(-1 * nC, at=(5 * cm, 0, 0), name="Q2"))
    return s.view(cross_section="z=0").title("Дипол").field_lines()


def _png_hash(view) -> str:
    return hashlib.sha256(view.show(open=False).read_bytes()).hexdigest()


def _state(scene):
    points, euler, matrix = win.camera_state(scene.camera)
    return points.copy(), euler.copy(), matrix.copy()


def _same(a, b):
    return all(np.allclose(x, y) for x, y in zip(a, b, strict=True))


# -- 3.1: the loop --------------------------------------------------------------------------------
def test_window_returns_and_leaves_everything_as_before(fake_window, tmp_path, monkeypatch):
    import manim

    s, q3, view = problem_4()
    monkeypatch.chdir(tmp_path)
    (tmp_path / "before").mkdir()
    monkeypatch.chdir(tmp_path / "before")
    force_before, png_before = s.force_on(q3), _png_hash(view)
    renderer_before = manim.config.renderer

    (tmp_path / "after").mkdir()
    monkeypatch.chdir(tmp_path / "after")
    made = fake_window(frames=3)
    assert view.window(prompt=False) is None
    assert os.listdir(".") == []
    assert made[0].count == 3 and made[0].destroyed
    assert manim.config.renderer == renderer_before
    assert np.array_equal(np.asarray(s.force_on(q3)), np.asarray(force_before))
    assert _png_hash(view) == png_before


# -- 3.2: refresh and r in 3D ---------------------------------------------------------------------
def test_refresh_adds_a_layer_and_keeps_the_camera(fake_window):
    _, _, view = problem_4()
    seen = {}

    def drag_then_add_layer(scene):
        scene.on_mouse_drag(np.zeros(3), np.array([0.3, 0.1, 0]), 1, 0)
        scene.on_mouse_drag(np.zeros(3), np.array([0.1, 0.1, 0]), 2, 0)
        seen["camera"] = _state(scene)
        seen["body"] = scene.fieldlab_parts["bodies"][0].get_center().copy()
        seen["layers"] = len(scene.fieldlab_parts["layers"])
        view.equipotentials()
        # refresh() blocks until the loop has redrawn, so it is called from another thread
        seen["thread"] = threading.Thread(target=scene.fieldlab_session.refresh)
        seen["thread"].start()

    def check(scene):
        seen["thread"].join(timeout=10)
        seen["after_layers"] = len(scene.fieldlab_parts["layers"])
        seen["after_camera"] = _state(scene)
        seen["after_body"] = scene.fieldlab_parts["bodies"][0].get_center().copy()
        seen["on_screen"] = all(id(g) in set(map(id, scene.mobjects))
                                for g, _ in scene.fieldlab_parts["layers"])

    fake_window(frames=20, actions={2: drag_then_add_layer, 15: check})
    view.window(prompt=False)
    assert not seen["thread"].is_alive()
    assert seen["after_layers"] == seen["layers"] + 1 and seen["on_screen"]
    assert _same(seen["after_camera"], seen["camera"])
    assert np.allclose(seen["after_body"], seen["body"])     # the scene stays where it was moved


def test_larger_text_after_refresh_keeps_the_camera(fake_window):
    """view.text_size = "large" and refresh() in the prompt (sizes-and-opacity, system-view spec
    "Changing the size in the window")."""
    _, _, view = problem_4()
    seen = {}

    def drag_then_resize(scene):
        scene.on_mouse_drag(np.zeros(3), np.array([0.3, 0.1, 0]), 1, 0)
        seen["camera"] = _state(scene)
        seen["names"] = [n.height for n in scene.fieldlab_parts["body_labels"]]
        view.text_size = "large"
        seen["thread"] = threading.Thread(target=scene.fieldlab_session.refresh)
        seen["thread"].start()

    def check(scene):
        seen["thread"].join(timeout=10)
        seen["after_names"] = [n.height for n in scene.fieldlab_parts["body_labels"]]
        seen["after_camera"] = _state(scene)

    fake_window(frames=20, actions={2: drag_then_resize, 15: check})
    view.window(prompt=False)
    assert not seen["thread"].is_alive()
    assert np.allclose(np.array(seen["after_names"]) / np.array(seen["names"]), 1.25, rtol=1e-3)
    assert _same(seen["after_camera"], seen["camera"])


def _change_then_refresh(view, change):
    """Turn the camera, change the view in the prompt's way, refresh(); what the scene shows."""
    seen = {}

    def act(scene):
        scene.on_mouse_drag(np.zeros(3), np.array([0.3, 0.1, 0]), 1, 0)
        seen["camera"] = _state(scene)
        change(view)
        seen["thread"] = threading.Thread(target=scene.fieldlab_session.refresh)
        seen["thread"].start()

    def check(scene):
        seen["thread"].join(timeout=10)
        parts = scene.fieldlab_parts
        seen["kinds"] = [layer.kind for layer in scene.fieldlab_view.layers]
        seen["groups"] = len(parts["layers"])
        # OpenGL mobjects cannot be read after the window ends: count the rows now
        seen["legend"] = None if parts["legend"] is None else len(parts["legend"])
        seen["bodies"] = len(parts["bodies"])
        seen["axes"] = len(parts["axes"]) + len(parts["axis_labels"]) + len(parts["ticks"])
        seen["after_camera"] = _state(scene)

    return seen, {2: act, 15: check}


def test_remove_then_refresh_keeps_the_camera(fake_window):
    """remove-layers, system-view scenario "Removing a layer from the prompt"."""
    _, _, view = problem_4()
    seen, actions = _change_then_refresh(view, lambda v: v.remove("field_lines"))
    fake_window(frames=20, actions=actions)
    view.window(prompt=False)
    assert not seen["thread"].is_alive()
    assert seen["kinds"] == ["forces"] and seen["groups"] == 1
    assert seen["legend"] == 1
    assert _same(seen["after_camera"], seen["camera"])


def test_clear_then_refresh_leaves_the_bodies(fake_window):
    _, _, view = problem_4()
    seen, actions = _change_then_refresh(view, lambda v: v.clear())
    fake_window(frames=20, actions=actions)
    view.window(prompt=False)
    assert not seen["thread"].is_alive()
    assert seen["kinds"] == [] and seen["groups"] == 0 and seen["legend"] is None
    assert seen["bodies"] == 3
    assert _same(seen["after_camera"], seen["camera"])


# -- optional-axes (task 3.1) ---------------------------------------------------------------------
def _axis_mobjects(scene):
    parts = scene.fieldlab_parts
    shown = set(map(id, scene.mobjects))
    return sum(id(mob) in shown for mob in (*parts["axes"], *parts["axis_labels"],
                                            *parts["ticks"]))


@pytest.mark.parametrize("which", ["3d", "section"])
def test_a_turns_the_axes_off_and_on(fake_window, which):
    """system-view scenario "Axes off and on with a key": the camera stays, view.axes follows."""
    view = problem_4()[2] if which == "3d" else dipole_section()
    seen = {}

    def turn(scene):
        scene.on_mouse_drag(np.zeros(3), np.array([0.3, 0.1, 0]), 1, 0)
        seen["axes_before"] = _axis_mobjects(scene)
        seen["camera"] = _state(scene)

    def press(key):
        def act(scene):
            scene.on_key_press(ord("a"), 0)
            seen[key] = (_axis_mobjects(scene), view.axes, _state(scene))
        return act

    fake_window(frames=8, actions={1: turn, 3: press("off"), 5: press("on")})
    view.window(prompt=False)
    assert seen["axes_before"] > 0
    count, axes, camera = seen["off"]
    assert count == 0 and axes is False and _same(camera, seen["camera"])
    count, axes, camera = seen["on"]
    assert count == seen["axes_before"] and axes is True and _same(camera, seen["camera"])


def test_axes_off_from_the_prompt_keeps_the_camera(fake_window):
    """system-view scenario "Turning the axes off from the prompt"."""
    _, _, view = problem_4()

    def off(v):
        v.axes = False

    seen, actions = _change_then_refresh(view, off)
    fake_window(frames=20, actions=actions)
    view.window(prompt=False)
    assert not seen["thread"].is_alive()
    assert seen["axes"] == 0 and seen["kinds"] == ["lines", "forces"] and seen["bodies"] == 3
    assert _same(seen["after_camera"], seen["camera"])


def test_print_theme_from_the_prompt_keeps_the_camera(fake_window):
    """svg-and-print-theme, system-view scenario "Changing the theme in the window"."""
    _, _, view = problem_4()

    def to_print(v):
        v.theme = "print"

    seen, actions = _change_then_refresh(view, to_print)
    before = {}

    def background(key):
        def read(scene):
            before[key] = tuple(scene.renderer.background_color)
        return read

    actions = {1: background("start"), **actions, 16: background("after")}
    fake_window(frames=20, actions=actions)
    view.window(prompt=False)
    assert not seen["thread"].is_alive()
    assert before["start"][:3] == (0, 0, 0) and before["after"][:3] == (1, 1, 1)
    assert seen["kinds"] == ["lines", "forces"] and seen["bodies"] == 3
    assert _same(seen["after_camera"], seen["camera"])


def test_a_that_cannot_redraw_leaves_the_axes_setting(fake_window, capsys):
    s, _, view = problem_4()
    seen = {}

    def press(scene):
        s._entries.clear()          # the system can no longer be drawn
        scene.on_key_press(ord("a"), 0)
        seen["axes"] = _axis_mobjects(scene)

    fake_window(frames=4, actions={2: press})
    view.window(prompt=False)
    assert view.axes is True and seen["axes"] > 0
    assert "could not be redrawn" in capsys.readouterr().err


# -- legend-toggle (task 2.1) ---------------------------------------------------------------------
def _legend_shown(scene):
    legend = scene.fieldlab_parts["legend"]
    return legend is not None and any(mob is legend for mob in scene.mobjects)


@pytest.mark.parametrize("which", ["3d", "section"])
def test_l_turns_the_legend_off_and_on(fake_window, which):
    """system-view scenario "Legend off and on with a key": the camera stays, view.legend
    follows."""
    view = problem_4()[2] if which == "3d" else dipole_section()
    seen = {}

    def turn(scene):
        scene.on_mouse_drag(np.zeros(3), np.array([0.3, 0.1, 0]), 1, 0)
        seen["before"] = _legend_shown(scene)
        seen["camera"] = _state(scene)

    def press(key):
        def act(scene):
            scene.on_key_press(ord("l"), 0)
            seen[key] = (_legend_shown(scene), view.legend, _state(scene))
        return act

    fake_window(frames=8, actions={1: turn, 3: press("off"), 5: press("on")})
    view.window(prompt=False)
    assert seen["before"] is True
    shown, legend, camera = seen["off"]
    assert not shown and legend is False and _same(camera, seen["camera"])
    shown, legend, camera = seen["on"]
    assert shown and legend is True and _same(camera, seen["camera"])


def test_l_that_cannot_redraw_leaves_the_legend_setting(fake_window, capsys):
    s, _, view = problem_4()
    seen = {}

    def press(scene):
        s._entries.clear()          # the system can no longer be drawn
        scene.on_key_press(ord("l"), 0)
        seen["shown"] = _legend_shown(scene)

    fake_window(frames=4, actions={2: press})
    view.window(prompt=False)
    assert view.legend is True and seen["shown"]
    assert "could not be redrawn" in capsys.readouterr().err


# -- labels-toggle (task 2.1) ---------------------------------------------------------------------
def _names_shown(scene):
    shown = set(map(id, scene.mobjects))
    return sum(id(mob) in shown for mob in scene.fieldlab_parts["body_labels"])


@pytest.mark.parametrize("which", ["3d", "section"])
def test_n_turns_the_names_off_and_on(fake_window, which):
    """system-view scenario "Names off and on with a key": the camera stays, view.labels
    follows."""
    view = problem_4()[2] if which == "3d" else dipole_section()
    seen = {}

    def turn(scene):
        scene.on_mouse_drag(np.zeros(3), np.array([0.3, 0.1, 0]), 1, 0)
        seen["before"] = _names_shown(scene)
        seen["camera"] = _state(scene)

    def press(key):
        def act(scene):
            scene.on_key_press(ord("n"), 0)
            seen[key] = (_names_shown(scene), view.labels, _state(scene))
        return act

    fake_window(frames=8, actions={1: turn, 3: press("off"), 5: press("on")})
    view.window(prompt=False)
    assert seen["before"] > 0
    count, labels, camera = seen["off"]
    assert count == 0 and labels is False and _same(camera, seen["camera"])
    count, labels, camera = seen["on"]
    assert count == seen["before"] and labels is True and _same(camera, seen["camera"])


def test_n_that_cannot_redraw_leaves_the_names_setting(fake_window, capsys):
    s, _, view = problem_4()
    seen = {}

    def press(scene):
        s._entries.clear()          # the system can no longer be drawn
        scene.on_key_press(ord("n"), 0)
        seen["shown"] = _names_shown(scene)

    fake_window(frames=4, actions={2: press})
    view.window(prompt=False)
    assert view.labels is True and seen["shown"] > 0
    assert "could not be redrawn" in capsys.readouterr().err


# -- title-toggle (task 2.1) ----------------------------------------------------------------------
def _title_shown(scene):
    title = scene.fieldlab_parts["title"]
    return title is not None and any(mob is title for mob in scene.mobjects)


def test_t_turns_the_title_off_and_on(fake_window):
    """system-view scenario "Title off and on with a key": the camera stays, view.show_title
    follows."""
    view = dipole_section()
    seen = {}

    def drag(scene):
        scene.on_mouse_drag(np.zeros(3), np.array([0.3, 0.1, 0]), 1, 0)
        seen["before"] = _title_shown(scene)
        seen["camera"] = _state(scene)

    def press(key):
        def act(scene):
            scene.on_key_press(ord("t"), 0)
            seen[key] = (_title_shown(scene), view.show_title, _state(scene))
        return act

    fake_window(frames=8, actions={1: drag, 3: press("off"), 5: press("on")})
    view.window(prompt=False)
    assert seen["before"] is True
    shown, on, camera = seen["off"]
    assert not shown and on is False and _same(camera, seen["camera"])
    shown, on, camera = seen["on"]
    assert shown and on is True and _same(camera, seen["camera"])


def test_t_that_cannot_redraw_leaves_the_title_setting(fake_window, capsys):
    view = dipole_section()
    seen = {}

    def press(scene):
        view.system._entries.clear()          # the system can no longer be drawn
        scene.on_key_press(ord("t"), 0)
        seen["shown"] = _title_shown(scene)

    fake_window(frames=4, actions={2: press})
    view.window(prompt=False)
    assert view.show_title is True and seen["shown"]
    assert "could not be redrawn" in capsys.readouterr().err


def test_banner_says_how_to_remove_layers():
    text = win._banner()
    assert 'view.remove("field_lines")' in text and "view.clear()" in text
    assert "refresh()" in text and "exit()" in text


def test_banner_says_how_to_hide_the_axes_and_legend():
    text = win._banner()
    assert "view.axes = False" in text and "view.legend = False" in text
    assert "view.labels = False" in text and "view.show_title = False" in text
    assert "the keys a, l, n and t" in text


def test_r_restores_the_starting_3d_view(fake_window):
    _, _, view = problem_4()
    seen = {}

    def drag(scene):
        seen["start"] = scene.fieldlab_start_camera.copy()
        scene.on_mouse_drag(np.zeros(3), np.array([0.4, -0.2, 0]), 1, 0)
        seen["dragged"] = scene.camera.model_matrix.copy()

    def press_r(scene):
        scene.on_key_press(ord("r"), 0)
        seen["after_r"] = _state(scene)
        seen["recorded"] = scene.fieldlab_start

    fake_window(frames=5, actions={1: drag, 2: press_r})
    view.window(prompt=False)
    assert not np.allclose(seen["dragged"], seen["start"])
    assert np.allclose(seen["after_r"][2], seen["start"])
    assert _same(seen["after_r"], seen["recorded"])


@pytest.mark.parametrize("button", [2, 4], ids=["middle", "right"])
def test_dragging_moves_a_3d_view_with_its_names(fake_window, button):
    """Manim's shader draws fixed-orientation labels as if the camera stayed at the origin,
    so the window moves the scene, and the names must move with their charges."""
    _, _, view = problem_4()
    seen = {}

    def offsets(scene):
        parts = scene.fieldlab_parts
        spheres = [b.get_center() for b in parts["bodies"]]
        return [lab.get_center() - c for lab, c in zip(parts["body_labels"], spheres, strict=True)]

    def drag(scene):
        seen["camera"] = _state(scene)
        seen["offsets"] = offsets(scene)
        seen["body"] = scene.fieldlab_parts["bodies"][0].get_center().copy()
        seen["legend"] = scene.fieldlab_parts["legend"].get_center().copy()
        scene.on_mouse_drag(np.zeros(3), np.array([0.2, 0.1, 0]), button, 0)
        parts = scene.fieldlab_parts
        seen["moved"] = parts["bodies"][0].get_center() - seen["body"]
        seen["offsets_after"] = offsets(scene)
        seen["fixed_centres"] = all(
            np.allclose(sub.fixed_orientation_center, sub.get_center())
            for lab in parts["body_labels"] for sub in lab.get_family() if sub.has_points())
        seen["legend_after"] = parts["legend"].get_center().copy()
        seen["camera_after"] = _state(scene)

    def press_r(scene):
        seen["body_after_r"] = scene.fieldlab_parts["bodies"][0].get_center().copy()

    fake_window(frames=4, actions={1: drag, 2: lambda sc: sc.on_key_press(ord("r"), 0),
                                   3: press_r})
    view.window(prompt=False)
    assert _same(seen["camera_after"], seen["camera"])          # the camera did not move or turn
    assert np.linalg.norm(seen["moved"]) > 0.1                   # the scene did
    for before, after in zip(seen["offsets"], seen["offsets_after"], strict=True):
        assert np.allclose(before, after)                        # names stay with the charges
    assert seen["fixed_centres"]
    assert np.allclose(seen["legend_after"], seen["legend"])
    assert np.allclose(seen["body_after_r"], seen["body"])      # r moves it back


def test_scrolling_zooms_a_3d_view(fake_window):
    _, _, view = problem_4()
    seen = {}

    def scroll(scene):
        height = scene.renderer.get_pixel_shape()[1]
        seen["width"] = scene.camera.get_shape()[0]
        scene.on_mouse_scroll(np.zeros(3), np.array([0, 2 / height, 0]))     # one notch up
        seen["zoomed"] = scene.camera.get_shape()[0]
        seen["centre"] = scene.camera.get_center().copy()

    fake_window(frames=3, actions={1: scroll})
    view.window(prompt=False)
    assert np.isclose(seen["zoomed"], seen["width"] * win.ZOOM_PER_NOTCH)
    assert np.allclose(seen["centre"], 0)


# -- 3.3: cross-section controls ------------------------------------------------------------------
def test_cross_section_drag_scroll_and_r(fake_window):
    view = dipole_section()
    seen = {}

    def drag(scene):
        seen["start"] = _state(scene)
        seen["title"] = scene.fieldlab_parts["title"].get_center().copy()
        scene.on_mouse_drag(np.zeros(3), np.array([0.1, 0.05, 0]), 1, 0)
        seen["dragged"] = _state(scene)

    def scroll_up(scene):
        # one notch up, as the window reports it (offset normalised by the window height)
        height = scene.renderer.get_pixel_shape()[1]
        scene.on_mouse_scroll(np.array([1.0, 0.5, 0]), np.array([0, 2 / height, 0]))
        seen["zoomed"] = _state(scene)
        title = scene.fieldlab_parts["title"]
        seen["title_after"] = title.get_center().copy()
        seen["title_fixed"] = title.is_fixed_in_frame

    def press_r(scene):
        scene.on_key_press(ord("r"), 0)
        seen["after_r"] = _state(scene)

    fake_window(frames=6, actions={1: drag, 2: scroll_up, 3: press_r})
    view.window(prompt=False)
    start, dragged, zoomed = seen["start"], seen["dragged"], seen["zoomed"]
    # the plane never tilts: same angles and the same rotation part of the matrix
    for state in (dragged, zoomed):
        assert np.allclose(state[1], start[1])
        assert np.allclose(state[2][:3, :3], start[2][:3, :3])
    center = lambda state: state[0].mean(axis=0)  # noqa: E731
    width = lambda state: np.ptp(state[0][:, 0])  # noqa: E731
    assert not np.allclose(center(dragged), center(start))       # moved
    assert np.isclose(width(dragged), width(start))
    assert width(zoomed) < width(dragged)                         # zoomed in
    assert seen["title_fixed"]                                    # drawn in screen space
    assert np.allclose(seen["title_after"], seen["title"])
    assert _same(seen["after_r"], start)


# -- 3.4: errors ----------------------------------------------------------------------------------
def test_wrong_prompt_value(fake_window, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    view = dipole_section()
    for bad in ("yes", 1, 0):
        with pytest.raises(InvalidInputError, match="True, False or None"):
            view.window(prompt=bad)
    assert view.show(open=False).exists()


def test_no_display(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    view = dipole_section()
    with pytest.raises(DisplayError, match="DISPLAY") as info:
        view.window()
    assert "view.show()" in str(info.value) and "view.render(" in str(info.value)
    assert view.show(open=False).exists()


def test_window_that_cannot_be_created(tmp_path, monkeypatch):
    import manim

    monkeypatch.chdir(tmp_path)
    cause = RuntimeError("no OpenGL 3.3 context")

    def broken(renderer):
        raise cause

    monkeypatch.setattr(win, "_window_factory", broken)
    view = dipole_section()
    with pytest.raises(DisplayError, match=re.escape("view.show()")) as info:
        view.window(prompt=False)
    assert info.value.__cause__ is cause
    assert manim.config.renderer.value == "cairo"
    assert view.show(open=False).exists()
