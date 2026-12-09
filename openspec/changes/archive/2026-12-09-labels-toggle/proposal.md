# Proposal

## Why

`legend-toggle` gave the legend what `optional-axes` gave the axes: a checked `view.legend`, a key
in the window and a note in `print(view)`. The body names (`System.view(labels=False)`) still have
none of these: `view.labels` turns any value into `True` or `False` without a word, the window has
no key for it, and `print(view)` does not say the names are off. In a crowded scene a student wants
to see the field without the names and then with them again.

## What Changes

- **`view.labels`** becomes a checked property, like `view.axes` and `view.legend`: only `True` or
  `False`; any other value, given to `System.view` or to the setter, raises an error that says so
  and leaves the view unchanged. `labels=True` stays the default.
- **The key `n` in the window** turns the body names off and on, in 3D and in a cross-section,
  keeping the camera, and sets `view.labels` to match.
- **`print(view)`** adds "without names" to its first line, and lists every switch that is off
  ("without axes, legend or names").
- The window's banner, `README.md`, `docs/instalacija.md` and the docstrings mention `view.labels`
  and the key `n`.

## Non-goals

- Hiding the names of marked points (`view.point(..., name=...)`), force labels or equipotential
  values: they belong to their layers.
- Renaming the option to `names`.
- A version change: 0.8.0.dev0 is not released yet.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `visual-layers`: "Bodies" says that `view.labels` turns the names off and on and takes only
  `True` or `False`; "A view lists its layers" says that a view without names says so.
- `system-view`: "Mouse and keyboard in the window" gains the key `n`; "Prompt next to the window in
  a terminal" says the prompt can turn the names off and on, and that its banner says how.

## Impact

- `src/fieldlab/viz/view.py`: the checked `labels` property, `__repr__`.
- `src/fieldlab/viz/window.py`: the key `n` and the banner text.
- `src/fieldlab/physics/electrostatics/system.py`: the `System.view` docstring.
- Tests: `tests/viz/test_view_api.py`, `tests/viz/test_layers_api.py`, `tests/viz/test_window.py`.
- Docs: `README.md`, `docs/instalacija.md`.
- No change to calculations or to any picture drawn with names.
