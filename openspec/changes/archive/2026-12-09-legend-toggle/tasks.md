# Tasks

## 1. The switch

- [x] 1.1 Turn `View.legend` into a checked property over `_show_legend` with a shared `_check_switch(name, value)` used by `axes` too (D1), and name `view.legend` in the `System.view` docstring; extend `tests/viz/test_view_api.py`: `view.legend = False` then `compute()` gives no legend rows and `True` brings them back, and `"off"`, `0`, `1` and `None` given to `System.view` or to the setter raise an error naming `True` or `False` and leave `view.legend` unchanged; verify with pytest
- [x] 1.2 Add " without legend" / " without axes or legend" to `View.__repr__` (D3); extend `tests/viz/test_layers_api.py` with the spec's scenario and check that `clear()` keeps `legend=False`; verify with pytest and that the existing listing tests pass unchanged

## 2. The window

- [x] 2.1 Add the key `l` to `WindowScene.on_key_press` through a shared `_toggle(name)` (D2); extend `tests/viz/test_window.py` with the fake window: in a cross-section after a zoom, `l` leaves no legend in the scene, keeps the camera and sets `view.legend` to `False`, a second `l` brings it back; and a refresh that fails leaves `view.legend` as it was; verify with pytest
- [x] 2.2 Name `view.legend = False` and the key `l` in the banner (D4) and in its test; verify with pytest

## 3. Docs

- [x] 3.1 Document `view.legend` and the key `l` in `README.md` and, in Serbian Latin, in `docs/instalacija.md`; verify by running the new snippet as written

## 4. Integration

- [x] 4.1 Run `uv run pytest`, `uv run pytest -m slow`, `uv run ruff check` and `openspec validate legend-toggle --strict`; verify that all pass and that `tests/viz/cairo_baseline.json` and `examples/slike/` are unchanged
- [x] 4.2 Ask the user to run an example (`uv run python examples/zadatak_027.py`), press `l` twice, then type `view.legend = False`, `refresh()` and `view` in the prompt; verify by the user's confirmation before archiving
  - Result: the user ran the example (`python examples/zadatak_027.py`), and confirmed the key `l` and `view.legend = False` with `refresh()` work. Nothing to fix.
