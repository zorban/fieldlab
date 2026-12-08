# Spec Delta

## MODIFIED Requirements

### Requirement: Axes and units
The view SHALL show coordinate axes labelled `x`, `y` and `z` (in a cross-section, only the two
in-plane axes), with a few tick values. The tick values SHALL be written in one unit chosen to fit the
size of the region: mm, cm or m. The unit SHALL be shown in the axis labels, for example `x [cm]`.
When the tip of an arrow drawn with `view.field_vectors(at=[...])` reaches the end of an axis or
past it, that axis SHALL be drawn longer, so that its arrowhead and label lie beyond the arrow's tip.
The tick values SHALL stay those of the region.

#### Scenario: Small system in millimetres
- **WHEN** a view's region spans −15 mm to 15 mm
- **THEN** the axis ticks are labelled in mm and the axis labels read `x [mm]`, `y [mm]` and `z [mm]`

#### Scenario: Arrow along an axis
- **WHEN** book problem 19 is drawn in the cross-section `"z=0"` with `view.field_vectors(at=[P])`,
  where `P` lies on the x axis near its end and `E` at `P` points along +x
- **THEN** the x axis ends beyond the arrow's tip, the label `x [cm]` does not overlap the arrow, and
  the x axis's tick values are the same as without the arrow

#### Scenario: Axes without arrows at points
- **WHEN** a view draws only grid arrows, or arrows at points whose tips are well inside the region
- **THEN** its axes have the same ends as before this change
