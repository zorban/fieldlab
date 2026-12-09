# Proposal

## Why

The axes, the legend and the body names can each be turned off and on, from code, from the prompt
and with a key in the window. The title cannot: a title set with `view.title(...)` can only be
left out by not calling it, and a cross-section's default title ("Пресек z = 0") cannot be left
out at all. For a slide or a figure that has its own caption, the title on the picture is in the
way.

## What Changes

- **`System.view(show_title=False)`** draws the picture without its title, the one set with
  `view.title(...)` or a cross-section's default one. `show_title=True` stays the default.
- **`view.show_title`** reads and sets the choice later. Turning it off keeps the text, so turning
  it on brings the same title back. It takes only `True` or `False`. The name is not `title`,
  because `view.title(text)` already sets the text.
- **The key `t` in the window** turns the title off and on, keeping the camera, and sets
  `view.show_title` to match.
- **`print(view)`** adds "without title" to its first line, with the other switches that are off.
- The window's banner, `README.md`, `docs/instalacija.md` and the docstrings mention
  `show_title` and the key `t`.

## Non-goals

- A program-wide default, or changing how a title looks.
- A version change: 0.8.0.dev0 is not released yet.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `system-view`: "Serbian text on screen" says the title can be turned off with `show_title`;
  "Mouse and keyboard in the window" gains the key `t`; "Prompt next to the window in a terminal"
  says the prompt can turn the title off and on, and that its banner says how.
- `visual-layers`: "A view lists its layers" says that a view without its title says so.

## Impact

- `src/fieldlab/physics/electrostatics/system.py`: the `show_title` argument of `System.view`.
- `src/fieldlab/viz/view.py`: the `show_title` argument and property, no title in `compute()` when
  off, `__repr__`.
- `src/fieldlab/viz/window.py`: the key `t` and the banner text.
- Tests: `tests/viz/test_view_api.py`, `tests/viz/test_layers_api.py`, `tests/viz/test_window.py`.
- Docs: `README.md`, `docs/instalacija.md`.
- No change to calculations or to any picture drawn with its title.
