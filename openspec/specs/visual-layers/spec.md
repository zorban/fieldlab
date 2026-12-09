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
`System.view(labels=False)` SHALL hide the labels, and `view.labels` SHALL read the choice; setting it
SHALL change it for everything drawn afterwards. `labels` SHALL take only `True` or `False`: any other
value, given to `System.view` or to `view.labels`, SHALL raise an error that says so and SHALL leave
the view unchanged.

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

#### Scenario: Names off later
- **WHEN** a user sets `view.labels = False` on a view of book problem 4 and shows it
- **THEN** the picture shows the three charges without their names; `view.labels = True` brings
  the names back

#### Scenario: Names switch is not a switch
- **WHEN** a user writes `view.labels = "off"` or `s.view(labels=None)`
- **THEN** an error says that labels must be `True` or `False`, and the view keeps its names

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

Arrows at given points SHALL be sized for being the subject of the picture rather than one cell of
a grid. The strongest arrow of an `at=` layer, and a single arrow alone, SHALL be 15% of the
region's largest side long. Every other arrow of the layer SHALL be measured against the strongest:
its length SHALL drop linearly with the logarithm of the ratio of the strongest `|E|` to its own,
reaching a quarter of the longest length when the ratio is 10, and SHALL stay at that quarter for
larger ratios. Its colour SHALL follow the same scale, so that two arrows of nearly equal strength
have nearly equal lengths and colours. The arrowhead of an arrow at a given point SHALL be no
larger than that of an arrow 8% of the region's largest side long (the longest arrow at a given
point before this change), so that a longer arrow gets a longer shaft rather than a bigger head.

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
- **THEN** exactly one arrow is drawn, at `(0, a, 0)`, and its length is 15% of the region's largest
  side

#### Scenario: Arrows at points of similar strength
- **WHEN** a user draws `view.field_vectors(at=[O, M])` for book problem 28, where `|E|` at `M` is
  1.52 times weaker than at `O`
- **THEN** the arrow at `O` is 15% of the region's largest side long, and the arrow at `M` is
  between 85% and 88% of that length

#### Scenario: A much weaker point
- **WHEN** an `at=` layer has two points whose `|E|` differ by a factor of 100
- **THEN** the weaker arrow is a quarter of the stronger arrow's length

#### Scenario: Grid arrows unchanged
- **WHEN** a view draws `view.field_vectors()` without `at=`
- **THEN** its arrows have the same lengths and colours as before this change, and the Cairo
  baseline is unchanged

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
SHALL be drawn faded at its projection. When a field-vector arrow of the same view starts at the
point, the label SHALL be placed on the side of the dot away from that arrow, as the picture shows
it, so that the arrow does not cover the label.

#### Scenario: Point A
- **WHEN** a user calls `view.point((a, 0, 0), "A")`
- **THEN** a dot labelled `A` is drawn at `(a, 0, 0)`

#### Scenario: Label clear of the arrow at the point
- **WHEN** a view has `view.point(M, "M")` and `view.field_vectors(at=[M])`, in a 3D view or in a
  cross-section
- **THEN** in the rendered picture the label `M` does not overlap the arrow that starts at `M`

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
cross-section's plane, if any), whether it is drawn without axes, without a legend, without names or without its title, and its layers in the order they
were added, each written as the layer method's call with the arguments that differ from their
defaults. Sources given to `forces` SHALL be written by their names, and a width that matches one of
the words `"thin"`, `"normal"` and `"thick"` SHALL be shown as that word. A view without layers SHALL
say that it has none. A view with all of these SHALL be listed as before.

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

#### Scenario: A view without legend
- **WHEN** a user sets `view.legend = False` on a cross-section of the dipole with field lines and
  prints it, and then also sets `view.axes = False` and prints it again
- **THEN** the first line says the view is in the cross-section without legend, and the second time
  without axes or legend

#### Scenario: A view without names
- **WHEN** a user sets `view.labels = False` on a 3D view of book problem 4 and prints it, and then
  also sets `view.axes = False` and `view.legend = False` and prints it again
- **THEN** the first line says the view is in 3D without names, and the second time without axes,
  legend or names

#### Scenario: A view without title
- **WHEN** a user sets `view.show_title = False` on a cross-section of the dipole and prints it
- **THEN** the first line says the view is in the cross-section without title

### Requirement: Arrowheads in 3D
In a 3D view, every arrowhead SHALL stay readable from any camera angle. This covers field vectors,
forces and their components, field-line arrowheads and the axes' arrowheads. Seen from any
direction, the width of a head across the arrow SHALL be at least 70% of its width when seen
face-on. This SHALL hold for the starting camera, for a video that moves the camera and for a
camera turned in the window. A head's length, colour and opacity SHALL be the same as without this
rule. In a cross-section, arrowheads SHALL be drawn as before.

#### Scenario: Head seen from the side
- **WHEN** book problem 9 is drawn in 3D with `view.field_vectors(at=[M])`
- **THEN** the arrowhead at `M`, projected with the view's starting camera, is at least 70% as wide
  as it is when seen face-on

#### Scenario: Any camera angle
- **WHEN** an arrow in a 3D view points along `(1, 1, 0)` and its head is projected along each of a
  set of directions spread over the sphere
- **THEN** in every direction the projected width of the head across the arrow is at least 70% of
  its face-on width

#### Scenario: Every kind of arrowhead
- **WHEN** a 3D view has field vectors, forces with components, field lines and axes
- **THEN** every arrowhead of each of them meets the 70% rule

#### Scenario: Cross-sections unchanged
- **WHEN** a cross-section is drawn with field vectors, field lines and equipotentials
- **THEN** its picture is the same as before this change (the cross-section case of the Cairo
  baseline is unchanged)
