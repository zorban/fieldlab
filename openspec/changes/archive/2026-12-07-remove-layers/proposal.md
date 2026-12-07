# Proposal

## Why

A view can only grow. In the window's prompt a student can add field lines with
`view.field_lines()` and `refresh()`, but cannot take them away again to compare the picture
with and without them. Calling the same method again adds a second layer rather than changing
the first, which also leaves no way to replace a layer, for example with a thinner one.
Today the only workaround is editing `view.layers`, a list of internal objects such as
`LinesSpec(...)`. That workaround came up while the user tried the sizes-and-opacity change in
the window.

## What Changes

- **`view.remove(kind)`** removes every layer that the method `kind` added: `"field_vectors"`,
  `"field_lines"`, `"equipotentials"`, `"forces"` or `"point"`. It returns the view, so it can be
  chained, for example `view.remove("field_lines").field_lines(width="thin")`.
  - A name that is not a layer method raises an error that lists the five names.
  - When the view has no layer of that kind, an error says so and lists the layers it has, so a
    typo or a wrong guess is not silently ignored.
- **`view.clear()`** removes every layer and returns the view. The title, camera, text size,
  alphabet and legend setting stay.
- **A view shows its layers.** `print(view)`, or `view` typed alone in the prompt, lists the
  layers in the order they were added, as the calls that made them (for example
  `field_lines(width="thin", opacity=0.5)`, `forces(on=Q3)`), so a student can see what
  `remove` will take away.
- After `remove` or `clear`, `refresh()` redraws the window without the removed layers, keeping
  the camera. A view with no layers still draws its bodies, axes and title.
- The window's banner and the docs (`README.md`, `docs/instalacija.md`) mention
  `view.remove(...)` and `view.clear()`.
- Version 0.5.0.dev0, so `pip install --upgrade` picks it up.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `visual-layers`: new requirements for removing layers (`remove`, `clear`) and for a view that
  lists its layers.
- `system-view`: the prompt next to the window can remove layers as well as add them, and its
  banner says how.

## Impact

- `src/fieldlab/viz/view.py`: `View.remove`, `View.clear`, `View.__repr__`; a readable form of
  each layer spec.
- `src/fieldlab/viz/window.py`: the banner text.
- Tests: `tests/viz/test_layers_api.py`, `tests/viz/test_window.py`, and a render of a view
  whose layers were all removed.
- Docs: `README.md`, `docs/instalacija.md`, the docstrings of `remove` and `clear`.
- `pyproject.toml` and `uv.lock`: version 0.5.0.dev0.
- No change to calculations, to the look of any picture, or to the Cairo baseline.
