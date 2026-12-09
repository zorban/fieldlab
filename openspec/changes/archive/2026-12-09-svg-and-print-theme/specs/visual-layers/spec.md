# Spec Delta

## MODIFIED Requirements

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
(`#E040FB` in the screen theme, a darker magenta in the print theme), a colour that no other part
of the picture uses or comes close to. The colours named in this requirement are those of the
screen theme; the print theme (system-view capability) SHALL keep every size, width, opacity and
position described here, with its own colours.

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

#### Scenario: Forces stand out in print
- **WHEN** book problem 4 is drawn with `theme="print"`, `field_lines()` and `forces(on=q3)`
- **THEN** the force arrow and its label are a dark magenta that differs clearly from the field
  lines, the red and blue charges and the black text, and the field lines are drawn at opacity 0.7
