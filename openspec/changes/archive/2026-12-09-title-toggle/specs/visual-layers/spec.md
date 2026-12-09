## MODIFIED Requirements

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
