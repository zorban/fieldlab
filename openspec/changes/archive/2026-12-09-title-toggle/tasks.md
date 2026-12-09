# Tasks

## 1. The switch

- [x] 1.1 Add `show_title: bool = True` to `System.view` (docstring) and `View.__init__`, the checked `View.show_title` property, and `title=None` in `compute()` when it is off (D1); extend `tests/viz/test_view_api.py`: a cross-section with `show_title=False` computes no title, a user title comes back after `False` then `True`, `view.title(...)` while off is shown once turned on, and `"off"`, `0`, `1` and `None` given to `System.view` or to the setter raise an error naming `True` or `False` and leave the setting unchanged; verify with pytest
- [x] 1.2 Add "title" to the switches listed by `View.__repr__` (D3); extend `tests/viz/test_layers_api.py` with the spec's scenario, all four off, and `clear()` keeping it; verify with pytest

## 2. The window

- [x] 2.1 Add `ord("t"): "show_title"` to `_KEY_SWITCHES` (D2); extend `tests/viz/test_window.py` with the fake window: in a cross-section after a drag, `t` leaves no title in the scene, keeps the camera and sets `view.show_title` to `False`, a second `t` brings it back; a refresh that fails leaves the setting as it was; verify with pytest
- [x] 2.2 Name `view.show_title = False` and the key `t` in the banner (D4) and in its test; verify with pytest

## 3. Docs

- [x] 3.1 Document `show_title`, `view.show_title` and the key `t` in `README.md` and, in Serbian Latin, in `docs/instalacija.md`; verify by running the new snippet as written

## 4. Integration

- [x] 4.1 Run `uv run pytest`, `uv run pytest -m slow`, `uv run ruff check` and `openspec validate title-toggle --strict`; verify that all pass and that `tests/viz/cairo_baseline.json` and `examples/slike/` are unchanged
- [x] 4.2 Ask the user to run an example (`python examples/zadatak_027.py`), press `t` twice, then type `view.show_title = False`, `refresh()` and `view` in the prompt; verify by the user's confirmation before archiving
  - Result: the user ran the example (`python examples/zadatak_027.py`), and confirmed the key `t` and `view.show_title = False` with `refresh()` work. Nothing to fix.
