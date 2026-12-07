# Tasks

## 1. Removing layers

- [x] 1.1 Add `View.remove(kind)` and `View.clear()` in `src/fieldlab/viz/view.py` (D1, D2), with docstrings that give an example and say that `remove` takes every layer of that kind; extend `tests/viz/test_layers_api.py`: `remove("field_lines")` drops both field-line layers and keeps the rest in order, the legend loses their rows, `remove(...).field_lines(width="thin")` chains, `clear()` empties the layers and keeps title, camera, text size, alphabet and legend setting, clearing twice is fine, an unknown name (`"lines"`, `3`, `None`) raises with the five names, a kind the view lacks raises naming the view's layers (or "no layers"), and the view is unchanged after each error; verify with pytest
- [x] 1.2 Render a cleared view (D2): extend `tests/viz/test_sizes_render.py` or `tests/viz/test_look.py` with book problem 4 given a title, field lines and equipotentials, then `clear()`: the Cairo scene builds, shows the bodies, names, axes and title, has no layer groups and no legend; and `remove("field_lines")` on the dipole cross-section gives a legend without the field-line row; verify with pytest, and that `tests/viz/cairo_baseline.json` is unchanged

## 2. A view lists its layers

- [x] 2.1 Add `call(view)` to each layer spec and `View.__repr__` (D3); add tests to `tests/viz/test_layers_api.py`: the scenario from the spec (`field_lines(width="thin", opacity=0.5)` and `forces(on=Q3)` in that order), every kind with defaults (`field_lines()` with no opacity shown, `field_vectors()` …), every argument set (`count`, `plane` in 3D, `density`, `at=[2 points]`, `levels` as a number and a list, `labels=True`, `components=True`, two sources in `on`, a numeric width `2.5`, `opacity=1` on field lines shown and on forces not), a cross-section's plane in the first line, and an empty view naming the five methods; verify with pytest

## 3. The window

- [x] 3.1 Change the window's banner (D4) in `src/fieldlab/viz/window.py`; extend `tests/viz/test_window.py`: with the fake window, `view.remove("field_lines")` and `refresh()` leave only the force layer in the scene and keep the camera, `view.clear()` and `refresh()` leave no layers and no legend, and the banner names `view.remove` and `view.clear`; verify with pytest

## 4. Docs and version

- [x] 4.1 Document `remove` and `clear` in `README.md` and `docs/instalacija.md`: in the prompt example (`view` to list the layers, `view.remove("field_lines")`, `refresh()`), and in the layer section (all layers of the kind go; the printed calls describe the layers and are not always code to paste); verify by running each snippet as written
- [x] 4.2 Raise the version to 0.5.0.dev0 in `pyproject.toml` with `uv lock`, and extend roadmap row 2b in `docs/idea.md` §12 with adding and removing layers in the prompt (D5); verify that `uv run python -c "import fieldlab; print(fieldlab.__version__)"` prints `0.5.0.dev0`

## 5. Integration

- [x] 5.1 Run the full suite (`uv run pytest`, then `uv run pytest -m slow`), `uv run ruff check`, `openspec validate remove-layers --strict` and `tests/test_core_without_manim.py`; verify that all pass with only the documented skips and that `tests/viz/cairo_baseline.json` is unchanged
- [x] 5.2 Upgrade fieldlab in the `elektrostatika` environment and ask the user to try `view`, `view.remove(...)`, `view.clear()` and `refresh()` in the window's prompt, and record the result; verify by the user's confirmation, and fix or record anything they report before archiving
  - Result: fieldlab 0.5.0.dev0 installed in `elektrostatika`; the user tried listing, removing and clearing layers with `refresh()` in the window's prompt and confirmed it works. Nothing to fix.
