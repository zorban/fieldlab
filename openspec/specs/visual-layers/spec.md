# visual-layers Specification

## Purpose

Defines what a view draws: the charged bodies themselves and the visual layers a student adds with
one call each (field vectors, field lines, equipotentials, forces and marked points), so that the
picture matches the physics the system calculates.

## Requirements

### Requirement: Layers are added by single calls
A view SHALL offer one method per visual layer: `field_vectors`, `field_lines`, `equipotentials`,
`forces` and `point`. Each method SHALL work with no arguments other than those marked as required
below, SHALL add a new layer each time it is called, and SHALL return the view so that calls can be
chained. The field and potential drawn by these layers SHALL be those of the whole system, in its
medium.

#### Scenario: Chained calls
- **WHEN** a user writes `s.view().field_lines().forces(on=q3).show()`
- **THEN** one image is produced that shows the field lines and the force on `q3`

#### Scenario: Two vector layers
- **WHEN** a user calls `view.field_vectors()` and then `view.field_vectors(at=[A])`
- **THEN** the view shows both the grid of arrows and the arrow at `A`

### Requirement: Bodies
Every source SHALL be drawn in its true position, size and orientation:

| Source | Drawn as |
|---|---|
| PointCharge | a sphere |
| LineSegment, InfiniteLine | a thin tube along the line |
| Ring, Arc | a thin tube along the circle or arc |
| Disc | a flat disc |
| Strip | a flat band |
| SphereSurface | a semi-transparent spherical shell |
| Ball | a semi-transparent solid sphere |

Positive charge SHALL be drawn in red, negative charge in blue and zero charge in grey. A body with a
non-uniform density SHALL be coloured point by point by the sign and size of its local density, so
that parts with opposite signs are visibly different. Point-charge spheres SHALL grow with `|Q|`, but
the smallest SHALL still be at least 40% of the size of the largest in the same view. Infinite bodies
SHALL be drawn across the whole region, with ends that fade out to show that they continue. Each body
SHALL carry a label with its name in the system, placed next to it so that it does not cover the body;
`System.view(labels=False)` SHALL hide the labels.

#### Scenario: Signs of point charges
- **WHEN** a view is made of book problem 4
- **THEN** Q₁ and Q₂ are drawn in red, Q₃ is drawn in blue, and Q₃'s sphere is the largest

#### Scenario: Non-uniform ring
- **WHEN** a ring has `Q_prime = Q0 * cos(phi)` and is drawn
- **THEN** the half with `cos φ > 0` is red, the other half is blue, and the colour fades to grey near
  `φ = ±90°`

#### Scenario: Infinite line
- **WHEN** a system has an infinite line along z and a 3D view is shown
- **THEN** the line spans the region's full z range and fades out at both ends

### Requirement: Field vectors
`view.field_vectors()` SHALL draw arrows of `E` at the points of a regular grid that fills the region:
a 3D grid in a 3D view and a 2D grid in the plane of a cross-section. `density=` SHALL set the number of
arrows along each axis. `view.field_vectors(at=[...])` SHALL instead draw one arrow at each given point;
the points SHALL accept numbers and Params. Each arrow SHALL point in the direction of `E` at its
point, with its tail there. Arrow lengths SHALL grow linearly with the logarithm of `|E|`, limited to a minimum and
a maximum length, so that arrows near charges do not cover the picture and weak-field arrows stay
visible. Arrow colours SHALL also show `|E|`, and the legend SHALL say that length and colour show the
field strength. Grid points that lie on or very near a body SHALL be left out without an error. A point
given in `at=` that lies on a body SHALL raise the same error as `System.E` does there.

#### Scenario: Direction of arrows
- **WHEN** field vectors are drawn for book problem 4
- **THEN** every arrow's direction agrees with the direction of `System.E` at its point within 1°

#### Scenario: Log-scaled length
- **WHEN** three arrows in one layer have `|E|` of 10, 100 and 1000 V/m, and none of them has the
  layer's shortest or longest arrow length
- **THEN** the three arrows' lengths increase in equal steps

#### Scenario: Grid point on a body
- **WHEN** a grid point falls on a line segment
- **THEN** no arrow is drawn there and no error is raised

#### Scenario: Arrow at a named point
- **WHEN** a user calls `view.field_vectors(at=[(0, a, 0)])`
- **THEN** exactly one arrow is drawn, at `(0, a, 0)`

### Requirement: Field lines
`view.field_lines()` SHALL draw field lines that start at the positively charged bodies and follow
`E`. The number of lines leaving a body SHALL be proportional to its charge: the body with the largest
charge magnitude SHALL get `count` lines (with a default suited to 3D or to a cross-section), and every
other body its proportional share, rounded. For an infinite body the charge on its visible part SHALL
be used. When the total negative charge is larger in magnitude than the total positive charge, lines
SHALL instead start at the negatively charged bodies, by the same rule, and be traced against `E`, so
that the lines that come from infinity are drawn too. Lines SHALL start evenly spread over the surface or around the body. A line SHALL
end when it reaches another body, leaves the region, or reaches a maximum length. Each line SHALL carry
at least one arrowhead that shows the direction of `E`. In a cross-section, lines SHALL start in the
plane and follow the in-plane part of `E`. In a 3D view, `plane="z=0"` (or another plane given as for a
cross-section) SHALL limit the starting points to that plane.

#### Scenario: Lines follow the field
- **WHEN** field lines are drawn for any system
- **THEN** at every point of every line, the line's direction agrees with `E` (or with `−E`, for lines
  traced from negative charges) within 2°

#### Scenario: Dipole
- **WHEN** a system has `+Q` at `(−d, 0, 0)` and `−Q` at `(d, 0, 0)` and the cross-section `"z=0"`
  is drawn with field lines
- **THEN** every line starts at `+Q`, and each line ends either at `−Q` or at the edge of the region

#### Scenario: Lines proportional to charge
- **WHEN** a system has charges `2Q` and `Q`, and `view.field_lines(count=16)` is drawn
- **THEN** 16 lines start at the first charge and 8 at the second

#### Scenario: Only negative charge
- **WHEN** a system has a single negative point charge
- **THEN** field lines are drawn ending at it, with arrowheads pointing towards it

### Requirement: Equipotentials
`view.equipotentials()` SHALL draw equipotential lines, the curves along which `V` is constant, in a
plane: in a cross-section, the cross-section plane; in a 3D view, the plane given by `plane=`
(`"z=0"` by default), drawn inside the 3D scene. `levels=` SHALL accept either a number of levels
(evenly spaced in `V` over the range of potentials in the plane, leaving out the extreme values near
charges) or an explicit list of potentials in volts. When the range of potentials includes 0, the level
`V = 0` SHALL be one of the automatic levels. `labels=True` SHALL write each line's potential next to it,
with its unit. In a system with an infinite body and no reference point, equipotentials with automatic levels and
no labels SHALL still be drawn, because their shape does not depend on the reference, but `labels=True`
or an explicit list of levels SHALL raise the same error as `System.V` does.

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

### Requirement: Forces
`view.forces(on=...)` SHALL draw the force from `System.force_on` on one source, or on each source in a
list, as a thick arrow. With no `on`, it SHALL draw the force on every finite source in the system. A
point charge's arrow SHALL start at the charge; a distributed body's arrow SHALL start at the centre of
its charge, with each part of the body weighted by the magnitude of its charge. Force arrows SHALL be scaled together, so that the largest force in the layer has a fixed
fraction of the region's size and the others are in proportion to it. Each arrow SHALL be labelled
`F` with the source's name as a subscript. `components=True` SHALL also draw the x, y and z components as
thinner dashed arrows from the same start, leaving out components smaller than 1e-3 of the force. A
force that is zero SHALL be drawn as no arrow, with the label "F = 0" at the source. Asking for the force
on an infinite body, or on a source that is not in the system, SHALL raise the same error as
`System.force_on`.

#### Scenario: Force on Q3
- **WHEN** a user calls `view.forces(on=q3)` for book problem 4
- **THEN** one arrow is drawn from Q₃ pointing in the −y direction, labelled `F` with subscript `Q₃`

#### Scenario: Components
- **WHEN** the force on a charge is `(3, 4, 0)` in some unit and `components=True`
- **THEN** a dashed arrow for the x component and one for the y component are drawn, and none for z

#### Scenario: Forces in proportion
- **WHEN** two forces of 1 nN and 2 nN are drawn in the same layer
- **THEN** the second arrow is twice as long as the first

### Requirement: Marked points
`view.point(at, name)` SHALL draw a small dot at `at` with the label `name`, for example `A`. A name
that ends in digits SHALL be shown with the digits as subscripts. A point outside the region SHALL raise
an error that names the point and the region. In a cross-section, a point that is not in the plane
SHALL be drawn faded at its projection.

#### Scenario: Point A
- **WHEN** a user calls `view.point((a, 0, 0), "A")`
- **THEN** a dot labelled `A` is drawn at `(a, 0, 0)`

### Requirement: Cross-section shows the in-plane field
In a cross-section, field vectors and field lines SHALL show the part of `E` that lies in the plane.
When the out-of-plane part of `E` is larger than 1% of `|E|` at any of the layer's points, the call
SHALL emit a warning that says the drawn field is a projection, because the plane is not a plane of
symmetry.

#### Scenario: Symmetry plane
- **WHEN** all charges lie in the plane `z = 0` and its cross-section is drawn with field vectors
- **THEN** no warning is emitted

#### Scenario: Not a symmetry plane
- **WHEN** a point charge is at `z = 0.1 m` and the cross-section `"z=0"` is drawn with field lines
- **THEN** a warning is emitted that says the drawn field lines are a projection

### Requirement: Accuracy and speed of the drawn field
The `E` and `V` that the layers use SHALL agree with `System.E` and `System.V` within 1e-3 relative at
every point that is farther from every body than 1% of the region's size. Grid arrows, field lines and
equipotential lines SHALL NOT be drawn closer to a body than that distance, except inside a ball, where
the field is defined. Arrows at points given explicitly with `at=` SHALL use the system's exact values
wherever they are. For a system of up to 10 sources of any kind, including
non-uniform densities, preparing the default `field_vectors`, `field_lines` and `equipotentials` layers
SHALL take less than 20 seconds on a typical laptop, not counting the rendering itself.

#### Scenario: Disc off its axis
- **WHEN** a uniform disc is drawn with field vectors
- **THEN** every arrow's direction agrees with `System.E` within 1°, and the strength used for its
  length and colour agrees with `|System.E|` within 1e-3 relative

#### Scenario: Non-uniform segment
- **WHEN** a segment with `Q_prime = Q0 * x / a` is drawn with field lines and equipotentials
- **THEN** preparing both layers takes less than 20 seconds
