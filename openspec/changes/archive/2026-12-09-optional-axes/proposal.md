# Proposal

## Why

Every view draws the coordinate axes, with their arrowheads, ticks, tick values and labels
`x [cm]`, ... In some pictures they get in the way: a ring or a sphere seen in 3D, a picture for a
lecture slide where only the shape of the field matters, or a crowded scene where the axes cross
field lines and names. A view can already leave out its legend (`legend=False`) and its body names
(`labels=False`), but not its axes. In the window's prompt, a student can only compare the picture
with and without the axes by building a new view.

## What Changes

- **`System.view(axes=False)`** makes a view without axes: no axis arrows, tick marks, tick values
  or axis labels, in 3D and in a cross-section. `axes=True` stays the default, so every picture
  drawn today is unchanged.
- **`view.axes`** reads and sets the choice later, for example `view.axes = False` and then
  `refresh()` in the window's prompt. It takes only `True` or `False`; any other value raises an
  error that says so.
- The choice holds for every output: `view.show()`, `view.render(...)` (`.png`, `.mp4`, `.gif`),
  `view.scene_class()` and `view.window()`.
- **The key `a` in the window** turns the axes off and on, in 3D and in a cross-section, keeping the
  camera. It changes `view.axes` too, so the prompt and a later `refresh()` agree with what the
  window shows.
- **A view says when it has no axes.** `print(view)` (or `view` typed in the prompt) adds "without
  axes" to its first line, so a student who pressed `a` can see why `show()` has none.
- `view.clear()` keeps the axes choice, as it keeps the legend setting.
- The window's banner, `README.md`, `docs/instalacija.md` and the docstrings mention `axes=False`,
  `view.axes` and the key `a`.
- Version 0.7.0.dev0, so `pip install --upgrade` picks it up (with the arrow changes since 0.6).

## Non-goals

- Hiding only the ticks, only the labels or a single axis.
- A program-wide default (`fieldlab.settings.axes`); it can follow if it is asked for.
- Any other change to how the axes look when they are shown.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `system-view`: "Axes and units" says that axes can be turned off with `axes=False` or
  `view.axes`; "Mouse and keyboard in the window" gains the key `a`; "Prompt next to the window in a
  terminal" says the prompt can turn the axes off and on, and that its banner says how.
- `visual-layers`: "A view lists its layers" says that a view without axes says so; "Removing
  layers" says that `clear()` keeps the axes setting.

## Impact

- `src/fieldlab/physics/electrostatics/system.py`: the `axes` argument of `System.view`.
- `src/fieldlab/viz/view.py`: the `axes` argument and property, no axes in `compute()` when off,
  `__repr__`.
- `src/fieldlab/viz/window.py`: the key `a` and the banner text.
- `src/fieldlab/viz/scene.py`: only if a view with no axes needs a guard (see design).
- Tests: `tests/viz/test_view_api.py`, `tests/viz/test_layers_api.py`, `tests/viz/test_look.py`,
  `tests/viz/test_window.py`, `tests/viz/test_opengl_scene.py`.
- Docs: `README.md`, `docs/instalacija.md`.
- `pyproject.toml` and `uv.lock`: version 0.7.0.dev0.
- No change to calculations, and none to the Cairo baseline (both cases keep their axes).
