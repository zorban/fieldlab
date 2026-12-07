# Spec Delta

## ADDED Requirements

### Requirement: Default look
The picture SHALL make the charges and forces stand out against the field around them. With the
default text size and line widths, text and lines SHALL have these sizes (text in Manim font
points, lines in Manim stroke widths):

| Element | Size |
|---|---|
| source names, point names, force labels | 30 |
| title | 30 |
| legend | 13 |
| axis labels (`x [mm]`) | 18 |
| tick values | 14 |
| potential values on equipotentials | 13 |
| force arrows | 8 |
| field vectors | 3 |
| field lines | 2 |
| equipotential lines | 1.2 |

Field lines and equipotential lines, with their arrowheads, potential values and legend swatches,
SHALL be drawn at opacity 0.7 by default, so that the field stays in the background; every other
layer SHALL be solid by default.

Force arrows, their components, their labels and their legend swatch SHALL be magenta
(`#E040FB`), a colour that no other part of the picture uses or comes close to.

The largest point charge in a view SHALL be drawn as a sphere whose radius is 1.5 % of the region's
largest side, and the others smaller as `|Q|` requires. Field lines SHALL start on a point
charge's sphere; only where the sphere is smaller than the distance within which the drawn field is
not accurate (1 % of the region's size) SHALL they start just outside that distance instead. Source names, point names and force labels SHALL be drawn on top of every line, arrow and
surface, in 3D views and in cross-sections, so that no line is drawn across them. Point charges (and other sources drawn as a dot) SHALL be drawn above the lines and arrows of every layer and under the names, so that a force arrow or field line never hides a charge's sign. The legend SHALL be in the bottom right corner of the frame, and a cross-section SHALL be moved or scaled only as far as needed to stay clear of it.

#### Scenario: Names stand out in a cross-section
- **WHEN** a cross-section of three point charges is drawn with field lines, labelled
  equipotentials and forces
- **THEN** the names `Q₁`, `Q₂`, `Q₃` and the force labels are more than twice the height of the
  potential values, and the equipotential lines are thinner than the field lines

#### Scenario: Names on top in 3D
- **WHEN** a 3D view of the same charges is drawn with equipotentials in the plane `z = 0`
- **THEN** no equipotential line, field line or sphere is drawn over a name

#### Scenario: A weak charge beside its force arrow
- **WHEN** a cross-section of 10 nC next to −0.3 nC is drawn with field lines and forces
- **THEN** the force arrows start at the charges but are drawn under their dots, so the weak
  charge's blue dot is fully visible, and its name is drawn over both

#### Scenario: Legend in the bottom right corner
- **WHEN** a cross-section of the dipole is drawn with its legend
- **THEN** the legend's rows (size 13) are in the bottom right corner of the frame, and no part of
  the plot overlaps them

#### Scenario: A quiet field by default
- **WHEN** book problem 4 is drawn with `view.field_lines()`, `view.equipotentials()` and
  `view.forces(on=q3)`
- **THEN** the field lines and equipotentials are drawn at opacity 0.7 and the force arrow solid

#### Scenario: Small charges
- **WHEN** a view's region is 40 mm across and its largest point charge is drawn
- **THEN** the sphere's radius is 0.6 mm, and field lines start at its surface

### Requirement: Line width and opacity of a layer
`view.field_vectors`, `view.field_lines`, `view.equipotentials` and `view.forces` SHALL accept
`width=` and `opacity=`, and `view.point` SHALL accept `opacity=`. `width` SHALL accept the words
`"thin"`, `"normal"` and `"thick"`, which scale the layer's line and arrow widths from the default
look by 0.6, 1 and 1.6, or a number from 0.25 to 4, which scales them by that factor; arrowheads
SHALL scale with the lines. `opacity` SHALL be a number greater than 0 and at most 1, where 1 is
solid. The layer's own labels (potential values, force labels, the point's name) SHALL be drawn
with the layer's opacity, and the layer's legend swatch SHALL be drawn with its width and opacity.
Where a layer is already drawn faded (a point outside a cross-section plane), the two opacities
SHALL multiply. The default width SHALL be `"normal"`, and the default opacity 0.7 for field lines
and equipotentials and 1 for the other layers; the defaults written out SHALL draw the same
picture as a layer added without the arguments, and `opacity=1` SHALL draw field lines and
equipotentials solid. Each layer added SHALL keep its own width and opacity, so the same
kind of layer can be added twice with different looks. Any other value (another word, a number
outside the range, `True` or `False`) SHALL raise an error, when the layer is added, that lists
the allowed words and range.

#### Scenario: Quiet field lines and a strong force
- **WHEN** a user adds `view.field_lines(width="thin", opacity=0.5)` and
  `view.forces(on=q3, width="thick")` to book problem 4
- **THEN** the field lines are drawn 0.6 times as wide as by default and half transparent, the
  force arrow 1.6 times as wide and solid, and the legend shows a thin, half-transparent swatch for
  the field lines

#### Scenario: Transparent equipotentials keep their labels in step
- **WHEN** a user adds `view.equipotentials(labels=True, opacity=0.4)` to a cross-section
- **THEN** the lines and their potential values are drawn with opacity 0.4

#### Scenario: Defaults are the default look
- **WHEN** field lines are added with `width="normal", opacity=0.7` and forces with
  `width="normal", opacity=1` in one view, and both without the arguments in another
- **THEN** both preview images are identical

#### Scenario: Wrong width or opacity
- **WHEN** a user writes `view.field_lines(width="bold")`, `view.forces(width=0)` or
  `view.equipotentials(opacity=0)`
- **THEN** an error is raised when the layer is added, listing `"thin"`, `"normal"`, `"thick"` and
  the range 0.25 to 4 for a width, or the range from 0 (not included) to 1 for an opacity

## MODIFIED Requirements

### Requirement: Equipotentials
`view.equipotentials()` SHALL draw equipotential lines, the curves along which `V` is constant, in a
plane: in a cross-section, the cross-section plane; in a 3D view, the plane given by `plane=`
(`"z=0"` by default), drawn inside the 3D scene. `levels=` SHALL accept either a number of levels
(evenly spaced in `V` over the range of potentials in the plane, leaving out the extreme values near
charges) or an explicit list of potentials in volts. When the range of potentials includes 0, the level
`V = 0` SHALL be one of the automatic levels. `labels=True` SHALL write the potentials of the lines
next to them, with their unit. A value that would overlap another value, a source or point name or
a force label SHALL be left out, so that every value shown is readable; in 3D, where the overlap
depends on the camera, a value SHALL be left out when it is closer than its own width to another
value or to a name. In a system with an infinite body and no reference point, equipotentials with
automatic levels and no labels SHALL still be drawn, because their shape does not depend on the
reference, but `labels=True` or an explicit list of levels SHALL raise the same error as
`System.V` does.

#### Scenario: Lines lie on their level
- **WHEN** equipotentials are drawn for book problem 4
- **THEN** at every point of a drawn line, `System.V` equals that line's level within 1e-3 of the
  range of levels

#### Scenario: Zero level of a dipole
- **WHEN** equipotentials are drawn in the plane `"z=0"` for `+Q` and `−Q` placed symmetrically about
  the y axis
- **THEN** one of the drawn lines is `V = 0`, and it runs along the y axis

#### Scenario: Labels need a reference
- **WHEN** a system has an infinite line, no reference point, and `view.equipotentials(labels=True)`
  is drawn
- **THEN** an error is raised that suggests `System(reference=...)`

#### Scenario: Crowded values are left out
- **WHEN** a cross-section of three point charges 10 mm apart is drawn with
  `view.equipotentials(labels=True)`
- **THEN** no two potential values overlap, no value overlaps a name or a force label, and every
  value shown names the potential of a drawn line
