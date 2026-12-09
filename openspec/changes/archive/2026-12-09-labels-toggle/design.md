# Design

## Context

- `View.__init__` stores `self.labels = bool(labels)`; `compute()` passes it to `ComputedView.labels`
  and the builder draws a body's name only when it is on (`scene.py`, `_Builder.body`). So every
  output already follows the setting, and `view.labels = False` with `refresh()` already works.
- `legend-toggle` added `_check_switch(name, value)`, the checked `legend` property, the shared
  `WindowScene._toggle(name)` behind the keys `a` and `l`, and " without ..." in `__repr__`.
- FieldLab binds `q`, `r`, `a` and `l` in the window; `n` is free (Manim's `key_to_function_map` is
  empty).

## Decisions

### D1. `labels` is a checked property

`View.labels` becomes a property over `self._show_labels`, checked with `_check_switch("labels",
...)` before anything is stored. Reading it gives the same bool as before, so the code and tests
that read `view.labels` are unchanged.

### D2. The key `n` toggles through `view.labels`

`on_key_press` maps `a`, `l` and `n` to `axes`, `legend` and `labels` and calls `_toggle(name)`: a
full redraw that keeps the camera and the pan, and puts the setting back if the redraw fails. `n`
for "names", the word the docs and the window use for what a student sees.

### D3. The listing

`__repr__` lists the switches that are off, in the order axes, legend, names: " without names",
" without axes or names", " without axes, legend or names". The word is "names", as in the docs;
a view with all three on is listed as before.

### D4. Banner and docs

The banner sentence names `view.axes`, `view.legend` and `view.labels` and the keys a, l and n.
`README.md` and `docs/instalacija.md` get an `n` row in the key table and a sentence after the
legend paragraph.

## Risks / Trade-offs

- **[`labels=0` or `None` now raise]** → As for `legend`; nothing in the repository passes them.
- **[`n` is a full redraw]** → Same as `a` and `l` (about 0.3 s on book problem 4).
