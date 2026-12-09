# Design

## Context

- `View.compute()` builds `ComputedView.axes`, a list of `Axis` (one per drawn axis) from
  `View._axes(region, unit)`, then lengthens them past arrows at points
  (`_reach_past_point_arrows`). `_Builder.axes()` in `scene.py` turns that list into the axis
  arrows and tick marks (one `VGroup`), the axis labels and the tick values.
- The builder loops over `c.axes`; nothing else reads them. With an empty list `axes()` returns an
  empty `VGroup` and two empty lists, and `_fit`, `_screen_box`, the tick filtering and the
  window's `_move_content` all handle empty groups and lists already (`_screen_box` drops parts
  with no points).
- `legend` and `labels` are plain attributes set in `View.__init__` and read in `compute()`, so
  `view.legend = False` then `refresh()` already works. `refresh()` in the window recomputes the
  view and rebuilds the scene, keeping the camera and the pan.
- `View` already has a method `_axes`, and `ComputedView` has a field `axes` (the list); tests read
  `scene.fieldlab_view.axes`, which is the `ComputedView`.
- `WindowScene.on_key_press` handles `r` and passes other keys to Manim, which handles `q` and
  otherwise looks the key up in `key_to_function_map` (empty in FieldLab). pyglet reports a letter
  key as its lowercase code, as the `r` handling already relies on.
- See proposal.md for why.

## Goals / Non-Goals

**Goals:**
- One switch, `axes`, on `System.view` and on the view, that removes everything that belongs to
  the axes, in every kind of output.
- A key in the window that does the same, without leaving the view and the window out of step.
- Pictures with axes stay exactly as they are.

**Non-Goals:**
- Hiding parts of the axes (ticks only, one axis), a program-wide setting, any change to how axes
  look.

## Decisions

### D1. The view computes no axes when they are off

`compute()` returns `axes=[]` when the switch is off, and does not call `_axes` or
`_reach_past_point_arrows`. The builder then draws no axis, tick or label, with no change to
`scene.py`.

- The choice is made once, where the axes are made, so `show`, `render`, `scene_class`, `window`
  and `refresh` all follow it.
- `scene.fieldlab_parts` keeps its keys: `axes` is an empty `VGroup`, `axis_labels` and `ticks`
  are empty lists. Tests and the window can rely on the keys being there.

**Alternatives rejected:**
- *A flag on `ComputedView` read by the builder.* The builder would compute axes and then throw
  them away, and every place that reads `c.axes` would need the flag.
- *Build the axes and leave them out of the scene.* The 2D fit and the 3D overlap check would still
  count them, so the picture would keep room for axes that are not there.

**Effect on the picture without axes.** In a cross-section the plot is fitted to its own geometry;
without the axes that box is smaller, and `_fit_inside` only shrinks and shifts, never enlarges, so
the plot keeps its scale and may move a little. In 3D the overlap check uses bodies and labels
only. Neither needs a change, but the render test (task 2.1) looks at both pictures.

### D2. `axes` is a checked property

`System.view(..., axes=True)` passes `axes` to `View.__init__`. `View.axes` is a property over
`self._show_axes` (not `self._axes`, which is the existing method). Its setter and `__init__`
accept only `True` or `False` (`isinstance(value, bool)`, which also rejects `0`, `1`, `None` and
strings) and otherwise raise `InvalidInputError`: `axes must be True or False; got 'no'`. The check
runs before the value is stored, so a wrong value leaves the view as it was.

- `legend` and `labels` use `bool(...)`, which would turn `view.axes = "off"` into `True` without a
  word. A student typing in the prompt gets a clear error instead. Tightening `legend` and `labels`
  the same way is left out of this change.
- `clear()` and `remove()` do not touch it (they only change `layers`).

### D3. The key `a` sets `view.axes` and refreshes

`WindowScene.on_key_press` handles `ord("a")`: it flips `view.axes` and calls `self._refresh()`, the
same redraw as `refresh()` from the prompt, which keeps the camera and the pan. If the redraw
raises (the system was changed in the prompt into a state that cannot be drawn), the key puts
`view.axes` back, the window keeps the scene it had, and the error is written as one line to
`stderr`. The handler is defined for 3D and cross-sections alike.

- One source of truth: the window draws what `view` says, so a later `refresh()`, `show()` or
  `print(view)` agrees with the window.
- It is as slow as a refresh (the field lines are traced again). For the gallery's examples that is
  well under the time a refresh takes after `view.equipotentials()`; task 3.1 measures it.

**Alternatives rejected:**
- *Hide the axis mobjects in place.* Instant, but a view opened with `axes=False` has no axis
  mobjects to show, a cross-section would keep its fit, and `view.axes` would have to be updated
  separately anyway.

### D4. The listing says "without axes"

`__repr__` adds ` without axes` after `in 3D` or `in the cross-section z=0` when the switch is off:
`View of 3 sources in 3D without axes, layers:`. With axes the text is unchanged, so the existing
listing tests and the gallery test stay as they are.

### D5. Banner and docs

The banner gets one sentence: `view.axes = False` (or the key a) hides the axes. `README.md`
gets a short "Axes" paragraph next to "Removing layers" and an `a` row in the window's key table;
`docs/instalacija.md` gets the same in Serbian Latin. `System.view`'s docstring names `axes` next
to `legend` and `labels`.

## Risks / Trade-offs

- **[`a` is slow on a heavy view]** → It is a full refresh. Acceptable for a toggle a student
  presses once or twice; if it is too slow in the gallery, hiding in place can be added later
  for the common case.
- **[A key press during a prompt `refresh()`]** → Both run on the window's thread (the prompt's
  `refresh()` is queued to `_loop`), so they never overlap.
- **[`isinstance(value, bool)` rejects `numpy.bool_`]** → Nobody computes this flag; the error
  message says what to write.

## Migration Plan

None: `axes=True` is the default and nothing that exists changes. Version 0.7.0.dev0 lets
`pip install --upgrade` pick it up.
