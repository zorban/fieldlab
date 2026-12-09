# Design

## Context

- `View._title` holds the text from `view.title(...)`; `compute()` sets `ComputedView.title` from
  `_title_parts(unit)`, which gives the user's title, a cross-section's default title, or `None`
  for a 3D view without one. With `None` the builder draws no title and fits the plot without
  room for one (`scene.py`, `_fit`).
- `axes`, `legend` and `labels` are checked switches (`_check_switch`), toggled in the window
  through `_KEY_SWITCHES` and `_toggle(name)`, and listed by `__repr__`.

## Decisions

### D1. `show_title`, a checked switch beside the text

`System.view(show_title=True)` passes it to `View.__init__`; `View.show_title` is a property over
`_show_title`, checked with `_check_switch("show_title", ...)`. `compute()` gives `title=None`
when it is off, and leaves `_title` alone, so turning it on again brings the same text back, and
`view.title(...)` while it is off sets the text for later.

- Not `title`: `view.title(text)` is a method used in every example, and an attribute of the same
  name would replace it.
- Not `view.title(False)`: one method taking either text or a switch, with nothing to read back.

### D2. The key `t`

`_KEY_SWITCHES` gains `ord("t"): "show_title"`; `_toggle` does the rest (a full redraw keeping
the camera and the pan, and the setting put back if it fails). In a cross-section the plot no
longer needs room for the title, so it may be drawn larger, as `show()` would draw it.

### D3. The listing

`__repr__` lists the switches that are off in the order axes, legend, names, title: " without
title", " without axes, legend, names or title". A view with all of them on is listed as before.

### D4. Banner and docs

The banner sentence names `view.show_title = False` and the key t with the others. `README.md`
and `docs/instalacija.md` get a `t` row in the key table and a "Title" sentence after "Names".

## Risks / Trade-offs

- **[The key `t` on a 3D view without a title changes nothing visible]** → It still flips
  `view.show_title`, and `print(view)` says so; a title added later stays hidden until `t` is
  pressed again, which the listing makes visible.
