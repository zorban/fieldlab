# Spec Delta

## MODIFIED Requirements

### Requirement: Removing layers
`view.remove(kind)` SHALL remove every layer added by the layer method named `kind`, one of
`"field_vectors"`, `"field_lines"`, `"equipotentials"`, `"forces"` and `"point"`, and keep the other
layers in their order. `view.clear()` SHALL remove every layer. Both SHALL return the view so that
calls can be chained, and SHALL leave the view's title, camera, text size, alphabet, legend setting
and axes setting as they were. A view whose layers were all removed SHALL still draw its bodies and
title, and its axes unless they are turned off, with no legend rows. Any other `kind` SHALL raise an
error that lists the five names, and a `kind` of which the view has no layer SHALL raise an error
that names the layers the view has (or says it has none); in both cases the view SHALL be left
unchanged.

#### Scenario: Replacing the field lines
- **WHEN** a view of book problem 4 has `field_lines()` and `forces(on=q3)`, and the user calls
  `view.remove("field_lines").field_lines(width="thin")`
- **THEN** the view has two layers, the force and then thin field lines, and its picture shows the
  force and one set of thin field lines

#### Scenario: Both field-line layers go
- **WHEN** a view has `field_lines()`, `forces()` and `field_lines(width="thick")`, and the user
  calls `view.remove("field_lines")`
- **THEN** only the force layer is left, and the legend has no field-line row

#### Scenario: A clean slate
- **WHEN** a view with a title, field lines and equipotentials is cleared with `view.clear()` and
  shown
- **THEN** the picture shows the charges with their names, the axes and the title, and no lines and
  no legend

#### Scenario: Clearing keeps the axes off
- **WHEN** a view made with `axes=False` and field lines is cleared with `view.clear()` and shown
- **THEN** the picture shows the charges with their names and no axes, and `view.axes` is `False`

#### Scenario: A layer the view does not have
- **WHEN** a view with field lines and forces gets `view.remove("equipotentials")`
- **THEN** an error says that the view has no equipotentials and names its layers, field lines and
  forces, and the view still has both

#### Scenario: A name that is not a layer
- **WHEN** a user writes `view.remove("lines")`
- **THEN** an error lists `"field_vectors"`, `"field_lines"`, `"equipotentials"`, `"forces"` and
  `"point"`

### Requirement: A view lists its layers
Printing a view, or typing it alone at a Python prompt, SHALL show which system it draws (a
cross-section's plane, if any), whether it is drawn without axes, and its layers in the order they
were added, each written as the layer method's call with the arguments that differ from their
defaults. Sources given to `forces` SHALL be written by their names, and a width that matches one of
the words `"thin"`, `"normal"` and `"thick"` SHALL be shown as that word. A view without layers SHALL
say that it has none. A view with axes SHALL be listed as before this change.

#### Scenario: Listing a view in the prompt
- **WHEN** a view of book problem 4 has `field_lines(width="thin", opacity=0.5)` and
  `forces(on=q3)`, and the user types `view` in the window's prompt
- **THEN** the output lists `field_lines(width="thin", opacity=0.5)` and then `forces(on=Q3)`

#### Scenario: An empty view
- **WHEN** a user prints a view right after `view.clear()`
- **THEN** the output says the view has no layers and names the methods that add them

#### Scenario: A view without axes
- **WHEN** a user sets `view.axes = False` on a 3D view of book problem 4 with field lines and
  prints it
- **THEN** the first line says the view of 3 sources is in 3D without axes, and `field_lines()`
  follows
