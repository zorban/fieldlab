## MODIFIED Requirements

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

### Requirement: A view lists its layers
Printing a view, or typing it alone at a Python prompt, SHALL show which system it draws (a
cross-section's plane, if any), whether it is drawn without axes, without a legend or without names, and its layers in the order they
were added, each written as the layer method's call with the arguments that differ from their
defaults. Sources given to `forces` SHALL be written by their names, and a width that matches one of
the words `"thin"`, `"normal"` and `"thick"` SHALL be shown as that word. A view without layers SHALL
say that it has none. A view with axes, a legend and names SHALL be listed as before.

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
