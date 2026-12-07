# Design

## Context

- A view keeps its layers as a list of small frozen specs in `View.layers` (`VectorsSpec`,
  `LinesSpec`, `EquipotentialsSpec`, `ForcesSpec`, `PointSpec`), one per layer method call. Each
  spec holds the checked arguments, including `width` and `opacity`.
- `View.compute()` turns the list into geometry each time the view is shown, rendered or
  refreshed. The legend is built from the layers, so it follows the list.
- The window's `refresh()` removes every mobject and builds the scene again from
  `view.compute()`, keeping the camera. A shorter list needs nothing new there.
- `View` has no `__repr__`, so `view` typed in the prompt prints `<fieldlab.viz.view.View object at
  0x…>`, and `view.layers` prints internal class names.
- See proposal.md for why.

## Goals / Non-Goals

**Goals:**
- Remove layers by the name of the method that added them, and remove all of them.
- Show a view's layers in the form the student typed them.
- Fail loudly on a name that is wrong or not in the view, without changing the view.

**Non-Goals:**
- Removing one layer out of several of the same kind (for example one of two points, or the
  force on one source only). `remove` takes all of a kind; the student adds back what they want.
- Changing a layer in place (`view.field_lines.width = ...`). Removing and adding covers it.
- Undo, or removing bodies from the system (that is `System`'s job).
- Any change to how pictures look.

## Decisions

### D1. `remove(kind)` takes every layer of that kind

`View.remove(kind)` maps the method name to its spec class and keeps the specs of other classes,
in order. It returns `self`.

- The names are the layer methods' own names, so a student who typed `view.field_lines()` types
  `view.remove("field_lines")`.
- Checks run before the list changes: a non-string or unknown name raises `InvalidInputError`
  listing the five names; a name with no layer in the view raises `InvalidInputError` naming the
  layers the view has (as in D3), or saying it has none.

**Alternatives rejected:**
- *Remove only the last layer of that kind.* With two field-line layers, the student would have to
  know which one goes. "Remove the field lines" means all of them.
- *Remove by position* (`view.remove(0)`). Students do not count layers, and positions shift after
  each removal.
- *Accept the method itself* (`view.remove(view.field_lines)`). A second way to say the same thing,
  and a bound method is harder to explain than a name.
- *Ignore a name the view does not have.* In the prompt that hides a typo; the error lists what is
  there instead.

### D2. `clear()` removes every layer

`View.clear()` empties `layers` and returns `self`. It does not raise on an empty view: clearing
twice is harmless. The title, camera, text size, alphabet, legend setting and region stay, because
they belong to the view, not to a layer.

A view with no layers already builds: bodies, axes and title are drawn, and `_Builder.legend()`
returns `None` when there are no rows. A test pins this down for Cairo and for the window.

### D3. A view prints its layers

`View.__repr__` returns a few lines:

```
View of 3 sources in 3D, layers:
  field_lines(width="thin", opacity=0.5)
  forces(on=Q3)
```

A cross-section says `in the cross-section z=0`. An empty view says
`no layers (add them with field_vectors(), field_lines(), equipotentials(), forces() or point())`.

Each spec gets a `call(view)` method that writes its method call with only the arguments that
differ from the method's defaults:
- `width` as its word when it equals one of `LINE_WIDTHS`, otherwise as a number.
- `opacity` only when it differs from that method's default (0.7 for field lines and
  equipotentials, 1 for the rest).
- `forces(on=...)` by the sources' names (`System.name_of`), a list for more than one;
  `components=True` when set.
- `field_vectors(at=...)` as the number of points (`at=[3 points]`), since the coordinates are long.
- `point((x, y, z), "A")` with the coordinates in metres, as `as_point` stored them.
- `equipotentials(levels=..., labels=True)`, and `plane=` only in 3D when it is not `z=0`.
- `field_lines(count=..., plane=...)` likewise.

The text is English, like FieldLab's error messages; on-screen words in the picture stay Serbian.

**Alternatives rejected:**
- *Make `view.layers` print nicely.* `layers` is the internal list the scene reads; giving it a new
  type for printing would touch every consumer. The repr is enough, and `view.layers` stays as is.
- *A separate `view.list()` method.* Typing `view` is what students already do in a prompt.

### D4. The window's banner

The banner becomes: "FieldLab: the window is open. Your variables and `view` are here. Change
them, or add and remove layers (view.field_lines(), view.remove("field_lines"), view.clear()),
then refresh() redraws the window. exit() closes it."

### D5. Version

0.5.0.dev0, so `pip install --upgrade` (and the `elektrostatika` environment, which holds a copy)
picks it up. The roadmap gets no new row: row 2b's deliverable says the prompt can add and remove
layers.

## Risks / Trade-offs

- **[`remove("forces")` also drops forces the student wanted to keep]** → The docstring and docs
  say it removes all force layers, and show adding back `forces(on=q1)`.
- **[The printed calls are not always valid Python]** (`at=[3 points]`, source names instead of
  variables) → They are a description, not code to paste. The docs say so.
- **[A repr that raises would break the prompt's echo]** → `call()` uses only values the specs
  already hold; tests print every kind of layer, with defaults and with every argument set.
