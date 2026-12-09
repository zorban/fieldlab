# Design

## Context

- `View.__init__` stores `self.legend = bool(legend)`; `compute()` returns `legend=[]` when it is
  off, and the builder then draws no legend (`fieldlab_parts["legend"]` is `None`). So
  `view.legend = False` and `refresh()` already work, and every output follows the setting.
- `optional-axes` added the checked `View.axes` property (`_check_axes`), " without axes" in
  `__repr__`, the key `a` (`WindowScene._toggle_axes`: flip, `_refresh()`, restore on error) and a
  banner sentence. Its design (D2) left tightening `legend` and `labels` for later.
- Manim's own key handling only binds `q` in FieldLab (`key_to_function_map` is empty); FieldLab
  binds `r` and `a`.

## Decisions

### D1. `legend` is a checked property

`View.legend` becomes a property over `self._show_legend`, checked like `axes`: only `True` or
`False` (`isinstance(value, bool)`), otherwise `InvalidInputError: legend must be True or False;
got 'off'`, raised before anything is stored. `_check_axes` becomes `_check_switch(name, value)`,
used by both. Reading `view.legend` gives the same bool as before, so code and tests that read it
are unchanged. `legend=0`, `1` or `None` used to work and now raise; nothing in the repository or
the examples passes them, and the message says what to write.

### D2. The key `l` toggles through `view.legend`

As D3 of optional-axes: `on_key_press` handles `ord("l")`, flips `view.legend` and calls
`_refresh()`, which keeps the camera and the pan; on an error it restores `view.legend`, keeps the
scene and writes one line to `stderr`. `_toggle_axes` becomes `_toggle(name)`, shared by both keys.

- A full redraw rather than hiding the legend mobject: in a cross-section the plot is fitted clear
  of the legend, so without it the plot may be drawn larger, as `show()` would draw it.

### D3. The listing

`__repr__` adds after the place: " without axes", " without legend", or " without axes or legend".
Views with both are listed as before.

### D4. Banner and docs

The banner's axes sentence names both: `view.axes = False` / `view.legend = False` (or the keys a
and l) hide the axes and the legend. `README.md` and `docs/instalacija.md` get an `l` row in the
key table and a sentence in the axes paragraph.

## Risks / Trade-offs

- **[`legend=0` or `None` now raise]** → A clear message; accepted for a student-facing prompt where
  `"off"` silently meaning "on" is worse.
- **[`l` is as slow as a refresh]** → Same as `a` (about 0.3 s on book problem 4).
