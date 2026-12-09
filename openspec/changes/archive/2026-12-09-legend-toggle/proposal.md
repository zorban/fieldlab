# Proposal

## Why

A view can leave out its legend with `System.view(legend=False)`, but only as well as it could
leave out its axes before `optional-axes`: `view.legend` is a plain attribute that turns any value
into `True` or `False` without a word (`view.legend = "off"` keeps the legend), the window has no
key for it, and `print(view)` does not say that the legend is off. A student comparing a picture
with and without its legend in the window has to type `view.legend = False` and `refresh()`, and
cannot see from the listing why `show()` has no legend.

## What Changes

- **`view.legend`** becomes a checked property, like `view.axes`: it takes only `True` or `False`,
  and any other value, given to `System.view` or to the setter, raises an error that says so and
  leaves the view unchanged. `legend=True` stays the default.
- **The key `l` in the window** turns the legend off and on, in 3D and in a cross-section, keeping
  the camera. It changes `view.legend` too, so the prompt and a later `refresh()` agree with the
  window.
- **A view says when it has no legend.** `print(view)` adds "without legend" to its first line
  ("without axes or legend" when both are off).
- The window's banner, `README.md`, `docs/instalacija.md` and the docstrings mention
  `view.legend` and the key `l`.

## Non-goals

- Hiding single legend rows, moving the legend, or a program-wide default.
- A key for the body names (`labels`); it can follow the same way if it is asked for.
- A version change: 0.8.0.dev0 is not released yet.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `system-view`: "Serbian text on screen" says the legend can also be turned off and on with
  `view.legend`, which takes only `True` or `False`; "Mouse and keyboard in the window" gains the
  key `l`; "Prompt next to the window in a terminal" says the prompt can turn the legend off and
  on, and that its banner says how.
- `visual-layers`: "A view lists its layers" says that a view without a legend says so.

## Impact

- `src/fieldlab/viz/view.py`: the checked `legend` property, `__repr__`.
- `src/fieldlab/viz/window.py`: the key `l` and the banner text.
- `src/fieldlab/physics/electrostatics/system.py`: the `System.view` docstring.
- Tests: `tests/viz/test_view_api.py`, `tests/viz/test_layers_api.py`, `tests/viz/test_window.py`.
- Docs: `README.md`, `docs/instalacija.md`.
- No change to calculations or to any picture drawn with a legend.
