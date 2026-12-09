# Tasks

## 1. The switch

- [x] 1.1 Turn `View.labels` into a checked property over `_show_labels` with `_check_switch` (D1), and name `view.labels` in the `System.view` docstring; extend `tests/viz/test_view_api.py`: `view.labels = False` then `compute().labels` is `False` and `True` brings it back, and `"off"`, `0`, `1` and `None` given to `System.view` or to the setter raise an error naming `True` or `False` and leave `view.labels` unchanged; verify with pytest
- [x] 1.2 List the switches that are off in `View.__repr__` (D3); extend `tests/viz/test_layers_api.py` with the spec's scenario and check that `clear()` keeps `labels=False`; verify with pytest and that the existing listing tests pass unchanged

## 2. The window

- [x] 2.1 Add the key `n` to `WindowScene.on_key_press` through `_toggle` (D2); extend `tests/viz/test_window.py` with the fake window: in 3D and in a cross-section after a drag, `n` leaves no body names in the scene, keeps the camera and sets `view.labels` to `False`, a second `n` brings them back; a refresh that fails leaves `view.labels` as it was; verify with pytest
- [x] 2.2 Name `view.labels = False` and the key `n` in the banner (D4) and in its test; verify with pytest

## 3. Docs

- [x] 3.1 Document `view.labels` and the key `n` in `README.md` and, in Serbian Latin, in `docs/instalacija.md`; verify by running the new snippet as written

## 4. Integration

- [x] 4.1 Run `uv run pytest`, `uv run pytest -m slow`, `uv run ruff check` and `openspec validate labels-toggle --strict`; verify that all pass and that `tests/viz/cairo_baseline.json` and `examples/slike/` are unchanged
- [x] 4.2 Ask the user to run an example (`python examples/zadatak_027.py`), press `n` twice, then type `view.labels = False`, `refresh()` and `view` in the prompt; verify by the user's confirmation before archiving
  - Result: the user ran the example (`python examples/zadatak_027.py`), and confirmed the key `n` and `view.labels = False` with `refresh()` work. Nothing to fix.
