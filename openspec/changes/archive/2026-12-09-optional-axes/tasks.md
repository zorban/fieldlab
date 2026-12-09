# Tasks

## 1. The switch

- [x] 1.1 Add `axes: bool = True` to `System.view` (passed on, named in its docstring next to `legend` and `labels`) and to `View.__init__`, the checked `View.axes` property over `_show_axes` (D2), and `axes=[]` in `View.compute()` when it is off, skipping `_axes` and `_reach_past_point_arrows` (D1); extend `tests/viz/test_view_api.py`: `s.view(axes=False).compute().axes == []`, a default 3D view has three axes and a cross-section two, `view.axes = False` then `compute()` gives none and `view.axes = True` brings them back, a cross-section without axes keeps its default title, and `"no"`, `0`, `1` and `None` given to `System.view` or to the setter raise an error naming `True` or `False` and leave `view.axes` unchanged; verify with pytest
- [x] 1.2 Add " without axes" to `View.__repr__` (D4), and check that `clear()` and `remove()` keep the setting; extend `tests/viz/test_layers_api.py`: the spec's scenario (`View of 3 sources in 3D without axes, layers:` then `field_lines()`), a cross-section (`... in the cross-section z=0 without axes, layers:`), an empty view without axes, and `axes=False` surviving `clear()` and `remove("field_lines")`; verify with pytest and that the existing listing tests and `tests/viz/test_gallery_views.py` pass unchanged

## 2. Pictures

- [x] 2.1 Render without axes under Cairo: extend `tests/viz/test_look.py` with book problem 4 in 3D (`field_lines()`, `forces(on=q3)`) and the dipole cross-section, each with `axes=False`: `fieldlab_parts` has an empty `axes` group and no `axis_labels` or `ticks`, and still has the bodies, the names, the legend and (cross-section) the title; a cleared view without axes draws its bodies and no axes; look at both pictures (written with `view.show(open=False)` and `view.render(...png)`) to check that the plot stays inside the frame and clear of the title and legend (design D1); verify with pytest, and that `tests/viz/test_cairo_unchanged.py` passes and `git diff tests/viz/cairo_baseline.json` is empty
- [x] 2.2 Under OpenGL: extend `tests/viz/test_opengl_scene.py` so that a 3D view and a cross-section with `axes=False` build with no axis mobjects and with their names and overlay; verify with pytest

## 3. The window

- [x] 3.1 Add the key `a` to `WindowScene.on_key_press` in `src/fieldlab/viz/window.py` (D3): flip `view.axes` and call `self._refresh()`; on an error, restore `view.axes`, keep the scene and write one line to `stderr`. Extend `tests/viz/test_window.py` with the fake window: in 3D, after a camera turn, `a` leaves no axis mobjects in the scene, keeps the camera state and sets `view.axes` to `False`, and a second `a` brings the axes back and sets it to `True`; the same in a cross-section; `view.axes = False` and `refresh()` from the session give a scene without axes and keep the camera; and a refresh that fails (a system emptied of sources) leaves `view.axes` as it was. Time `a` on book problem 4 with field lines and note it in this task; verify with pytest
  - Result: on book problem 4 with field lines and a force, one press of `a` redraws in 0.26 s (off) and 0.33 s (on), off-screen on this machine.
- [x] 3.2 Add the axes sentence to the banner (D5) and extend `test_banner_says_how_to_remove_layers` (or a new test) so the banner names `view.axes = False` and the key `a`; verify with pytest

## 4. Docs and version

- [x] 4.1 Document `axes=False`, `view.axes` and the key `a` in `README.md` (an "Axes" paragraph next to "Removing layers", an `a` row in the window's key table, `view.axes = False` with `refresh()` in the prompt example or right after it) and the same in Serbian Latin in `docs/instalacija.md` (D5); verify by running each new snippet as written (with `show(open=False)` for the picture)
- [x] 4.2 Raise the version to 0.7.0.dev0 in `pyproject.toml` with `uv lock`; verify that `uv run python -c "import fieldlab; print(fieldlab.__version__)"` prints `0.7.0.dev0`

## 5. Integration

- [x] 5.1 Run the full suite (`uv run pytest`, then `uv run pytest -m slow`), `uv run ruff check`, `openspec validate optional-axes --strict` and `tests/test_core_without_manim.py`; verify that all pass with only the documented skips and that `tests/viz/cairo_baseline.json` and `examples/slike/` are unchanged
- [x] 5.2 Ask the user to run an example from fieldlab (`uv run python examples/zadatak_027.py`), press `a` twice in the window, then type `view.axes = False`, `refresh()` and `view` in the prompt, and record the result; verify by the user's confirmation, and fix or record anything they report before archiving
  - Result: the user ran the example, pressed `a` and used `view.axes = False` with `refresh()` in the prompt, and confirmed it works. Nothing to fix.
