# system-view Specification

## Purpose

Lets a student turn a system they built in code into a picture or a video: a 3D scene or a 2D
cross-section, with axes, titles and a legend in Serbian Cyrillic or Latin, shown as a quick preview or rendered to
a file, from a script or a Jupyter notebook.

## Requirements

### Requirement: Creating a view
`System.view()` SHALL return a view of the system that visual layers can be added to and that can be
previewed or rendered. Every source in the system SHALL be drawn without any further call. The view
SHALL draw the system as it is when the view is shown or rendered, so sources added after
`System.view()` SHALL appear too. Creating or rendering a view SHALL NOT change the system or any
result it calculates. Calling `System.view()` on a system with no sources SHALL raise an error that
says to add sources first.

#### Scenario: View of book problem 4
- **WHEN** a user builds the three point charges of book problem 4 (chapter 1) and calls
  `s.view().show()`
- **THEN** an image is produced that shows the three charges and the coordinate axes

#### Scenario: Results unchanged by drawing
- **WHEN** a user asks `s.force_on(q3)`, then renders a view of `s`, then asks `s.force_on(q3)` again
- **THEN** both results are equal

#### Scenario: Empty system
- **WHEN** a user calls `System().view()`
- **THEN** an error is raised that says the system has no sources to draw

### Requirement: Drawing needs the rendering extra
Calling `System.view()` when Manim CE is not installed SHALL raise an error that names the
`fieldlab[viz]` install command and suggests `python -m fieldlab.doctor --viz`. Importing `fieldlab`
and doing calculations SHALL still not import manim.

#### Scenario: Manim missing
- **WHEN** a user without the `viz` extra calls `s.view()`
- **THEN** an error is raised whose message contains `fieldlab[viz]`

#### Scenario: Calculations stay manim-free
- **WHEN** a program imports `fieldlab`, builds a system and calculates `E`, `V` and a force, without
  calling `view()`
- **THEN** `manim` is not among the loaded modules

### Requirement: Region of the view
The view SHALL show a box-shaped region of space. By default the region SHALL contain every finite
body with a margin around it, and the part of each infinite body nearest to the finite bodies. A
system made only of infinite bodies SHALL get a region sized from the distances between them, or
from a strip's width; a single infinite line SHALL get a region with a half-width of 1 m centred on it. A
user SHALL be able to give the region as `System.view(region=((x1, x2), (y1, y2), (z1, z2)))` in
metres; numbers and Params SHALL be accepted. A range whose start is not below its end SHALL raise an
error. All three axes SHALL use the same screen scale, so shapes and angles are not distorted.

#### Scenario: Default region contains the charges
- **WHEN** a view is made of book problem 4 without a region
- **THEN** all three charges lie inside the drawn region, none of them on its edge

#### Scenario: Explicit region
- **WHEN** a user calls `s.view(region=((-a, a), (-a, a), (-a, a)))` with `a` a Param of value 0.1 m
- **THEN** the drawn region spans −0.1 m to 0.1 m on every axis

#### Scenario: Invalid range
- **WHEN** a user gives a region with the x range `(0.2, 0.1)`
- **THEN** an error is raised that names the x range and says the start must be below the end

### Requirement: Cross-section view
`System.view(cross_section=...)` SHALL make a 2D view of a plane perpendicular to a coordinate axis.
The plane SHALL be given as a string such as `"z=0"` (value in metres) or as a pair such as
`("y", h)`, where the value can be a number or a Param. The plane SHALL be shown face-on, with its two
in-plane axes. Each body SHALL be drawn by how it meets the plane:
- a body lying in the plane SHALL be drawn in full;
- a body crossing the plane SHALL be drawn as its cut: a curve or line that crosses the plane as a
  dot, a surface as a curve, and a ball as a filled disc;
- a body that does not meet the plane SHALL be drawn faded, as its projection onto the plane, with its
  name.
A plane on any other axis, or a string that cannot be read, SHALL raise an error that shows the
accepted forms.

#### Scenario: Infinite line seen end-on
- **WHEN** a system has an infinite line along z and the user calls `s.view(cross_section="z=0")`
- **THEN** the line is drawn as a dot at its crossing point

#### Scenario: Strip in cross-section
- **WHEN** a system has `Strip(rho_s, x=(-a, a), y=-h)` (long along z) and the view is the cross-section
  `"z=0"`
- **THEN** the strip is drawn as a segment from (−a, −h) to (a, −h)

#### Scenario: Charge off the plane
- **WHEN** a point charge is at z = 0.1 m and the view is the cross-section `"z=0"`
- **THEN** the charge is drawn faded at its projection, with its name

#### Scenario: Unsupported plane
- **WHEN** a user calls `s.view(cross_section="x+y=0")`
- **THEN** an error is raised that shows forms such as `"z=0"` and `("y", h)`

### Requirement: Axes and units
The view SHALL show coordinate axes labelled `x`, `y` and `z` (in a cross-section, only the two
in-plane axes), with a few tick values. The tick values SHALL be written in one unit chosen to fit the
size of the region: mm, cm or m. The unit SHALL be shown in the axis labels, for example `x [cm]`.

#### Scenario: Small system in millimetres
- **WHEN** a view's region spans −15 mm to 15 mm
- **THEN** the axis ticks are labelled in mm and the axis labels read `x [mm]`, `y [mm]` and `z [mm]`

### Requirement: Camera
A 3D view SHALL use a default oblique camera angle in which all three axes are visible.
`view.camera(phi=..., theta=...)`, with angles in degrees, SHALL set the camera's polar and azimuthal
angles. A cross-section view SHALL always be face-on, and calling `camera` on it SHALL raise an error
that says cross-sections are always shown face-on.

#### Scenario: Top view of a 3D scene
- **WHEN** a user calls `view.camera(phi=0, theta=-90)` and shows the view
- **THEN** the scene is seen from above, with the x axis to the right and the y axis up

### Requirement: Serbian text on screen
The words that FieldLab draws on screen (the legend, default titles and other text) SHALL be in Serbian
Cyrillic by default. `System.view(alphabet="latin")` SHALL draw them in Serbian Latin for that view, and
`fieldlab.settings.alphabet = "latin"` SHALL make Latin the default for views created afterwards. The
view's argument SHALL take precedence over the setting. Any value other than `"cyrillic"` or `"latin"`
SHALL raise an error that lists both. Symbols SHALL stay in Latin and Greek letters in both alphabets, as
in the book: source and point names, quantity symbols (`E`, `V`, `F`, `Q′`, `ρ_s`), formulas, the axis
letters `x`, `y`, `z`, units and SI prefixes (`mm`, `kV`). All Serbian letters SHALL render correctly
in upper and lower case: in Cyrillic including ђ, ћ, љ, њ, џ and ј, and in Latin č, ć, š, ž and đ.

`view.title(text)` SHALL set a title shown at the top of the picture, exactly as the user wrote it, in
either alphabet; parts of the title between `$` signs SHALL be typeset as formulas. The view SHALL show a
legend that names each visual layer, for example "Вектори електричног поља", "Линије електричног поља",
"Еквипотенцијалне линије" and "Сила на Q₃" (in Latin: "Vektori električnog polja", "Linije električnog
polja", "Ekvipotencijalne linije" and "Sila na Q₃"). The legend SHALL be shown by default, and
`System.view(legend=False)` SHALL turn it off. A cross-section view SHALL by default have the title
"Пресек z = 0" (in Latin "Presek z = 0", with its own axis and value), which `view.title` replaces.
Source names SHALL be shown with trailing digits as subscripts, so `Q3` is shown as `Q₃`.

#### Scenario: Cyrillic by default
- **WHEN** a view has field lines and the force on `Q3`, with no alphabet chosen
- **THEN** the legend lists "Линије електричног поља" and "Сила на Q₃", with `Q₃` in Latin letters

#### Scenario: Latin for one view
- **WHEN** a user calls `s.view(alphabet="latin")` and adds field lines
- **THEN** the legend lists "Linije električnog polja"

#### Scenario: Latin as the default
- **WHEN** a user sets `fieldlab.settings.alphabet = "latin"` and then calls `s.view()` and
  `s.view(alphabet="cyrillic")`
- **THEN** the first view's text is in Latin and the second view's text is in Cyrillic

#### Scenario: Axes keep Latin symbols
- **WHEN** a Cyrillic view's region is given in centimetres
- **THEN** the axis labels read `x [cm]`, `y [cm]` and `z [cm]`

#### Scenario: User title as written
- **WHEN** a user calls `view.title("Ђачки задатак: сила на $Q_3$ — Љ, Њ, Џ, ћ, ј")`, and in another
  view `view.title("Električno polje dve čestice — šema")`
- **THEN** each title appears exactly as written, all its letters render correctly, and `Q_3` is
  typeset as a formula

#### Scenario: Unknown alphabet
- **WHEN** a user calls `s.view(alphabet="greek")`
- **THEN** an error is raised that lists `"cyrillic"` and `"latin"`

### Requirement: Quick preview
`view.show()` SHALL render a single still image of the view at low quality and return the path of
the image file. In a Jupyter notebook it SHALL also display the image inline below the cell. In a
script it SHALL open the image in the system's default viewer, unless the call is
`view.show(open=False)`. Preview images SHALL be written to a `media/` directory in the current working
directory.

#### Scenario: Preview in Jupyter
- **WHEN** a user calls `view.show()` in a Jupyter notebook cell
- **THEN** the image is shown below the cell

#### Scenario: Preview without opening
- **WHEN** a script calls `view.show(open=False)`
- **THEN** an image file is written, its path is returned, and no viewer is opened

### Requirement: Render to a file
`view.render(path)` SHALL write the view to `path` and return the absolute path of the written file.
The file type SHALL follow the suffix: `.mp4` and `.gif` SHALL be animations, and `.png` SHALL be a
still image of the finished scene. In an animation, the bodies SHALL appear first, then each layer in
the order its method was called, then, in a 3D view, the camera SHALL orbit once around the scene. A
`quality` argument SHALL accept `"low"`, `"medium"` and `"high"`, with `"medium"` as the default. An
existing file at `path` SHALL be overwritten. Any other suffix or quality SHALL raise an error that
lists the accepted values, before any rendering starts. In Jupyter the rendered file SHALL also be
displayed inline.

#### Scenario: Video of book problem 4
- **WHEN** a user calls `view.render("zadatak_004.mp4")`
- **THEN** a video file `zadatak_004.mp4` is written in the current directory and its absolute path
  is returned

#### Scenario: Still image
- **WHEN** a user calls `view.render("slika.png", quality="high")`
- **THEN** a PNG image of the finished scene is written

#### Scenario: Unknown format
- **WHEN** a user calls `view.render("video.avi")`
- **THEN** an error is raised that lists `.mp4`, `.gif` and `.png`

### Requirement: Access to the Manim scene
`view.scene_class()` SHALL return a Manim scene class that draws the view exactly as `render` does. A
user SHALL be able to subclass it, call the parent's `construct`, and then add their own Manim
animations, which play after the view's own.

#### Scenario: Extending the scene
- **WHEN** a user subclasses `view.scene_class()`, calls `super().construct()` and then plays a
  `manim.Write` of an extra label, and renders it with Manim
- **THEN** the video shows the view followed by the extra label
