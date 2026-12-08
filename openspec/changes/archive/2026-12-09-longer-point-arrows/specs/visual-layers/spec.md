# Spec Delta

## MODIFIED Requirements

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
