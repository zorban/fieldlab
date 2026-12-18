# system-view Specification

## Purpose

Lets a student turn a system they built in code into a picture or a video: a 3D scene or a 2D
cross-section, with axes, titles and a legend in Serbian Cyrillic or Latin, shown as a quick
preview, rendered to a file or explored in a window with the mouse, from a script or a Jupyter
notebook.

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
and doing calculations SHALL still not import manim. When a web page shows the views (capability
`fieldlab-online`), `System.view()`, its layers, `view.show()` and `view.window()` SHALL work without
Manim, and SHALL behave as that capability describes.

#### Scenario: Manim missing
- **WHEN** a user without the `viz` extra calls `s.view()`
- **THEN** an error is raised whose message contains `fieldlab[viz]`

#### Scenario: Calculations stay manim-free
- **WHEN** a program imports `fieldlab`, builds a system and calculates `E`, `V` and a force, without
  calling `view()`
- **THEN** `manim` is not among the loaded modules

#### Scenario: A view on a web page
- **WHEN** a program running on the page, where Manim does not exist, makes a view with field lines
  and calls `view.window()`
- **THEN** no error is raised and the page receives the view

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
When the tip of an arrow drawn with `view.field_vectors(at=[...])` reaches the end of an axis or
past it, that axis SHALL be drawn longer, so that its arrowhead and label lie beyond the arrow's tip.
The tick values SHALL stay those of the region.

`System.view(axes=False)` SHALL make a view without axes: no axis lines or arrowheads, tick marks,
tick values or axis labels, in a 3D view and in a cross-section. `axes=True` SHALL be the default.
`view.axes` SHALL give the current choice, and setting it to `True` or `False` SHALL change it for
every later `show()`, `render(...)`, `scene_class()`, `window()` and `refresh()`. Any value other
than `True` or `False`, given to `System.view` or to `view.axes`, SHALL raise an error that says
`axes` must be `True` or `False`, and SHALL leave the view unchanged. Without axes, the bodies,
layers, names, title and legend SHALL be drawn as with them, and a cross-section's default title
SHALL still name its plane.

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

#### Scenario: A 3D picture without axes
- **WHEN** a user draws book problem 4 with `s.view(axes=False)`, adds `field_lines()` and
  `forces(on=q3)`, and calls `show()`
- **THEN** the image shows the charges with their names, the field lines, the force and the legend,
  and no axis, tick or axis label

#### Scenario: A cross-section without axes
- **WHEN** a user calls `s.view(cross_section="z=0", axes=False).show()`
- **THEN** the image has no axis, tick or axis label, and its title still reads that it is the
  cross-section `z = 0`

#### Scenario: Turning the axes off later
- **WHEN** a user makes `view = s.view()`, renders it, sets `view.axes = False` and renders it again
- **THEN** the first picture has axes and the second has none, and `view.axes` reads `False`

#### Scenario: Pictures with axes are unchanged
- **WHEN** a view is drawn with `axes=True` or without the argument
- **THEN** its picture is the same as before this change

#### Scenario: A wrong value
- **WHEN** a user writes `view.axes = "no"`
- **THEN** an error says that `axes` must be `True` or `False`, and `view.axes` keeps its value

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
`System.view(legend=False)` SHALL turn it off; `view.legend` SHALL read the choice and setting it
SHALL change it for everything drawn afterwards. `legend` SHALL take only `True` or `False`: any
other value, given to `System.view` or to `view.legend`, SHALL raise an error that says so and SHALL
leave the view unchanged. A cross-section view SHALL by default have the title
"Пресек z = 0" (in Latin "Presek z = 0", with its own axis and value), which `view.title` replaces.
`System.view(show_title=False)` SHALL draw the picture without its title, the user's or the
default one, and `view.show_title` SHALL read and set this choice later; turning it off SHALL keep
the title's text, so turning it on SHALL show the same title again. `show_title` SHALL take only
`True` or `False`: any other value SHALL raise an error that says so and SHALL leave the view
unchanged.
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

#### Scenario: Legend off later
- **WHEN** a view of book problem 4 has field lines and the user sets `view.legend = False`
- **THEN** the view computes no legend rows; setting `view.legend = True` brings them back

#### Scenario: Not a switch
- **WHEN** a user writes `view.legend = "off"` or `s.view(legend=None)`
- **THEN** an error says that legend must be `True` or `False`, and the view keeps its legend

#### Scenario: Title off and back
- **WHEN** a cross-section of the dipole has `view.title("Dipol")`, and the user sets
  `view.show_title = False` and then `view.show_title = True`
- **THEN** the view first computes no title, and then the title "Dipol" again

#### Scenario: Default title off
- **WHEN** a user calls `s.view(cross_section="z=0", show_title=False)`
- **THEN** the picture has no title

### Requirement: Text size
`System.view(text_size=...)` SHALL set the size of all text in the view: source and point names,
tick values, axis labels, equipotential values, force labels, the legend and the title. It SHALL
accept the words `"small"`, `"medium"` and `"large"`, which scale today's sizes by 0.8, 1 and 1.25,
or a number from 0.5 to 3, which scales them by that factor. Medium is the default look described
in the visual-layers capability. All text SHALL scale by the same factor, so names stay larger than
potential and tick values. `"medium"` SHALL be the default and SHALL draw the same picture as a view
created without the argument. `fieldlab.settings.text_size` SHALL set the
default for views created afterwards, and the view's argument SHALL take precedence over it.
`view.text_size` SHALL give the view's current factor, and assigning a word or a number to it
SHALL change the size for everything the view draws afterwards, with the same check. At
larger sizes, source names SHALL still be drawn beside their bodies rather than over them, and in
a cross-section the plot SHALL still be kept clear of the title and the legend; in a 3D view its
axes, bodies and labels SHALL be kept clear of them (field lines and vectors may pass under the
legend). Where the plot is made smaller for this, its text SHALL keep its size. The title and
legend SHALL stay inside the frame. Any other value
(another word, a number outside the range, `True` or `False`) SHALL raise an error that lists the
three words and the range. The text size SHALL apply in `show()`, `render()`, `scene_class()` and
`window()`.

#### Scenario: Larger text for a projector
- **WHEN** a user creates `s.view(text_size="large")` for book problem 4 and shows it
- **THEN** the names, tick values, legend and title are 1.25 times their medium size, and the names
  `Q₁`, `Q₂` and `Q₃` do not overlap their charges

#### Scenario: A factor
- **WHEN** a user creates `s.view(text_size=2)`
- **THEN** every piece of text is twice its medium size, also where the plot is made smaller to
  stay clear of the legend

#### Scenario: Large text in 3D
- **WHEN** a user shows book problem 4 in 3D with `text_size=2`
- **THEN** the legend in the bottom right corner covers none of the axes, charges and names; the
  plot is smaller and moved to make room for it

#### Scenario: Default from the settings
- **WHEN** a program sets `fieldlab.settings.text_size = "small"` and then creates two views, one
  with `text_size="large"`
- **THEN** the first view's text is 0.8 times its medium size and the second view's is 1.25 times

#### Scenario: Changing the size in the window
- **WHEN** a student types `view.text_size = "large"` and then `refresh()` in the prompt next to
  the window
- **THEN** the window shows the text 1.25 times its medium size, seen from the same camera angle

#### Scenario: Medium is the default
- **WHEN** a view is created with `text_size="medium"` and another one without the argument
- **THEN** both preview images are identical

#### Scenario: Wrong text size
- **WHEN** a user writes `s.view(text_size="huge")` or `s.view(text_size=10)`
- **THEN** an error is raised that lists `"small"`, `"medium"`, `"large"` and the range 0.5 to 3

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
The file type SHALL follow the suffix: `.mp4` and `.gif` SHALL be animations, and `.png` and `.svg`
SHALL be still images of the finished scene. An `.svg` file SHALL show the same picture as a `.png`
of the same view and quality, drawn as vector shapes: its lines, arrows, surfaces and letters SHALL
be vector paths, with no embedded bitmap, so that the picture scales without blur and its parts can
be selected, moved and recoloured in a vector editor. Its letters SHALL be outlines, so it SHALL look
the same on a computer without the fonts used to draw it. In the screen theme its background SHALL
be the theme's background colour (black); in the print theme it SHALL have no background, so that
the page it is placed on shows through. In an animation, the bodies SHALL appear first, then each layer in the order its
method was called, then, in a 3D view, the camera SHALL orbit once around the scene. A `quality`
argument SHALL accept `"low"`, `"medium"` and `"high"`, with `"medium"` as the default; for `.svg`
it SHALL set only the picture's nominal size in pixels. An existing file at `path` SHALL be
overwritten. Any other suffix or quality SHALL raise an error that lists the accepted values,
before any rendering starts. In Jupyter the rendered file SHALL also be displayed inline, `.svg`
included.

#### Scenario: Video of book problem 4
- **WHEN** a user calls `view.render("zadatak_004.mp4")`
- **THEN** a video file `zadatak_004.mp4` is written in the current directory and its absolute path
  is returned

#### Scenario: Still image
- **WHEN** a user calls `view.render("slika.png", quality="high")`
- **THEN** a PNG image of the finished scene is written

#### Scenario: Vector image for an exam
- **WHEN** a user draws book problem 4 in 3D with `field_lines()` and `forces(on=q3)` and calls
  `view.render("zadatak_004.svg")`
- **THEN** an SVG file is written whose picture, turned into pixels at the same size (on white,
  for a print SVG), matches `view.render("zadatak_004.png")` (the same shapes in the same colours
  and places), and the file contains vector paths and no embedded image

#### Scenario: A cross-section as SVG
- **WHEN** a user renders the dipole cross-section with field lines and labelled equipotentials to
  `slika.svg`
- **THEN** the SVG shows the same picture as the `.png`, with Cyrillic legend text and LaTeX names
  drawn as paths

#### Scenario: Unknown format
- **WHEN** a user calls `view.render("video.avi")`
- **THEN** an error is raised that lists `.mp4`, `.gif`, `.png` and `.svg`

### Requirement: Theme
`System.view(theme=...)` SHALL choose the colours a view is drawn in. `"screen"`, the default, SHALL
be the look described in the visual-layers capability: light text and lines on black, and SHALL
draw the same picture as a view created without the argument. `"print"` SHALL draw for paper: a
white background, black text, names and point markers, dark grey axes, and field lines,
equipotentials, field vectors and forces in colours that are readable on white. Each of these
colours, at the opacity it is drawn with by default, SHALL have a contrast ratio of at least 3:1
against white. Positive, negative and zero charge SHALL keep their colours (red, blue and grey) in
both themes. Sizes, line widths, opacities, positions and texts SHALL be the same in both themes;
only colours SHALL differ. `fieldlab.settings.theme` SHALL set the default for views created
afterwards, and the view's argument SHALL take precedence over it. `view.theme` SHALL give the
view's current theme, and assigning `"screen"` or `"print"` to it SHALL change the colours of
everything the view draws afterwards. Any other value SHALL raise an error that lists `"screen"`
and `"print"`, and SHALL leave the view unchanged. The theme SHALL apply in `show()`, `render()`
(every file type), `scene_class()` and `window()`.

#### Scenario: An exam picture
- **WHEN** a user draws book problem 4 with `s.view(theme="print")`, adds `field_lines()` and
  `forces(on=q3)`, and calls `view.render("zadatak_004.svg")`
- **THEN** the SVG has no background, so it sits on the white page; the title, names, legend text
  and tick values are black, Q₁ and Q₂ are red and Q₃ is blue, and the field lines and force arrow
  are clearly visible on white

#### Scenario: Screen is the default
- **WHEN** a view is created with `theme="screen"` and another one without the argument
- **THEN** both preview images are identical, and identical to the preview drawn before this change

#### Scenario: Default from the settings
- **WHEN** a program sets `fieldlab.settings.theme = "print"` and then creates two views, one with
  `theme="screen"`
- **THEN** the first view is drawn on white and the second on black

#### Scenario: Changing the theme in the window
- **WHEN** a student types `view.theme = "print"` and then `refresh()` in the prompt next to the
  window
- **THEN** the window shows the view on white, seen from the same camera angle

#### Scenario: Wrong theme
- **WHEN** a user writes `s.view(theme="dark")` or sets `view.theme = None`
- **THEN** an error is raised that lists `"screen"` and `"print"`, and the view's theme is unchanged

### Requirement: Access to the Manim scene
`view.scene_class()` SHALL return a Manim scene class that draws the view exactly as `render` does. A
user SHALL be able to subclass it, call the parent's `construct`, and then add their own Manim
animations, which play after the view's own.

#### Scenario: Extending the scene
- **WHEN** a user subclasses `view.scene_class()`, calls `super().construct()` and then plays a
  `manim.Write` of an extra label, and renders it with Manim
- **THEN** the video shows the view followed by the extra label

### Requirement: Interactive window
`view.window()` SHALL open the view in a live window on the screen and SHALL return only when the
window is closed. The window SHALL show the finished scene at once, without the build-up animation,
with the same bodies, layers, labels, axes, title and legend as `view.show()`, in the view's
alphabet. It SHALL work for 3D views and for cross-sections, from a script, from VS Code and from a
Jupyter notebook running on the same computer (where the cell runs until the window is closed).
Opening the window SHALL NOT change the system or the view: results of the system and later
`show()`, `render()` and `scene_class()` output SHALL be the same as without it. `window()` SHALL
write no image or video file.

#### Scenario: Book problem 4 in a window
- **WHEN** a script builds book problem 4, adds `view.field_lines()` and `view.forces(on=q3)`, and
  calls `view.window()`
- **THEN** a window opens showing the three charges with their names, the field lines, the force on
  `Q₃`, the axes with tick values and the Cyrillic legend, and the call returns after the window is
  closed

#### Scenario: Other output is unchanged
- **WHEN** a script calls `view.window()`, closes the window, and then calls `view.show()` and
  `s.force_on(q3)`
- **THEN** the preview image and the force are the same as when `window()` was not called

#### Scenario: Labels and text in the window
- **WHEN** the window shows a view with charge names, a title and a legend
- **THEN** the names and tick values are visible and face the viewer from every camera angle, and
  the title and legend stay fixed on the screen with the same letter weight as in `show()`

### Requirement: Mouse and keyboard in the window
In a 3D view, dragging with the left mouse button SHALL turn the camera around the scene,
dragging with the middle button SHALL move the scene, and the scroll wheel SHALL zoom. In a
cross-section the plane SHALL stay face-on: dragging with the left mouse button SHALL move the
plane and the scroll wheel SHALL zoom. In both, the key `r` SHALL restore the starting view and the
key `q` SHALL close the window, as SHALL the window's close button. The key `a` SHALL turn the axes
off when they are shown and on when they are not, keeping the camera position, and SHALL set
`view.axes` to match, so that the prompt, a later `refresh()` and later output draw what the window
shows. The key `l` SHALL do the same for the legend and `view.legend`, the key `n` for the
body names and `view.labels`, and the key `t` for the title and `view.show_title`. The title and the legend
SHALL NOT move or scale with the camera.

#### Scenario: Turning a 3D view
- **WHEN** the user drags with the left mouse button across a 3D view
- **THEN** the scene is seen from a different angle, while the legend stays where it was

#### Scenario: Zooming a cross-section
- **WHEN** the user scrolls up over a cross-section and then drags with the left mouse button
- **THEN** the plane is shown larger and moves with the mouse, and it is never tilted

#### Scenario: Back to the start
- **WHEN** the user has turned or zoomed the view and presses `r`
- **THEN** the view is shown as it was when the window opened

#### Scenario: Axes off and on with a key
- **WHEN** the window shows a 3D view with axes, the user turns the camera and presses `a`
- **THEN** the window shows the view without axes, seen from the same camera angle, and `view.axes`
  is `False`; pressing `a` again brings the axes back and sets `view.axes` to `True`

#### Scenario: Legend off and on with a key
- **WHEN** the window shows a cross-section with its legend, the user zooms and presses `l`
- **THEN** the window shows the view without the legend, with the same zoom, and `view.legend` is
  `False`; pressing `l` again brings the legend back and sets `view.legend` to `True`

#### Scenario: Names off and on with a key
- **WHEN** the window shows a 3D view with its body names, the user turns the camera and presses `n`
- **THEN** the window shows the view without the names, from the same camera angle, and
  `view.labels` is `False`; pressing `n` again brings the names back and sets it to `True`

#### Scenario: Title off and on with a key
- **WHEN** the window shows a cross-section with its title, the user drags the plane and presses `t`
- **THEN** the window shows the view without the title, with the plane where it was dragged, and
  `view.show_title` is `False`; pressing `t` again brings the title back and sets it to `True`

### Requirement: Prompt next to the window in a terminal
When `view.window()` is called from a program running in a terminal, including VS Code's Run
button and its integrated terminal, it SHALL also open an interactive Python prompt in that
terminal while the window is open. When the program runs in Jupyter, or when the input or output
is not a terminal, it SHALL open only the window. `view.window(prompt=True)` and
`view.window(prompt=False)` SHALL override this choice. In the prompt the names of the calling
program's scope SHALL be available (for example the system and its sources) together with the
view as `view`. Commands typed there SHALL be able to compute results, change the system, add
and remove layers of the view and turn its axes, legend, body names and title off and on (`view.axes = False`, `view.legend =
False`, `view.labels = False`, `view.show_title = False`), and `refresh()`
SHALL redraw the window from the current system and view while keeping the camera position. The
prompt's opening message SHALL say how to redraw, how to remove layers (`view.remove(...)`,
`view.clear()`), how to turn the axes, the legend, the names and the title off (`view.axes = False`, `view.legend =
False`, `view.labels = False`, `view.show_title = False`, or the keys `a`, `l`, `n` and `t`) and how to close the
window. `exit()` in the prompt SHALL close the window, and closing the window SHALL end the prompt;
in both cases `window()` then returns. The prompt SHALL need IPython: when IPython is not installed
and a prompt would be opened, the window SHALL open alone and a one-line message SHALL say how to
install IPython.

#### Scenario: Terminal session
- **WHEN** a student runs `python zadatak_004.py` in a terminal and the script calls
  `view.window()`
- **THEN** a window opens and the terminal shows a prompt in which `s.force_on(q3)` prints the force

#### Scenario: Adding a layer from the prompt
- **WHEN** the student types `view.equipotentials()` and then `refresh()` in the prompt
- **THEN** the window shows the equipotential lines as well, seen from the same camera angle as
  before

#### Scenario: Removing a layer from the prompt
- **WHEN** the window shows field lines and a force, and the student types
  `view.remove("field_lines")` and then `refresh()` in the prompt
- **THEN** the window shows the force without the field lines, seen from the same camera angle as
  before

#### Scenario: Turning the axes off from the prompt
- **WHEN** the window shows a view with axes, and the student types `view.axes = False` and then
  `refresh()` in the prompt
- **THEN** the window shows the same view without axes, seen from the same camera angle as before

#### Scenario: Run from VS Code
- **WHEN** the same script is run with VS Code's Run button
- **THEN** the window opens and VS Code's terminal shows the prompt, and the script continues
  after the window is closed

#### Scenario: Run in Jupyter
- **WHEN** a notebook cell calls `view.window()`
- **THEN** only the window opens, and the cell finishes when the window is closed

#### Scenario: Prompt turned off
- **WHEN** a script running in a terminal calls `view.window(prompt=False)`
- **THEN** only the window opens

#### Scenario: Without IPython
- **WHEN** `view.window()` is called in a terminal and IPython is not installed
- **THEN** the window opens without a prompt and a message says to run `pip install ipython` to
  get one

### Requirement: No window without a display
When no window can be opened (no graphical display, for example over SSH, on a server or in WSL
without a desktop, or no usable OpenGL), `view.window()` SHALL raise an error that says why and
suggests `view.show()` or `view.render(...)` instead, without leaving a half-open window or a
changed configuration behind. A `prompt` argument that is not `True`, `False` or `None` SHALL raise
an error before anything opens.

#### Scenario: No display
- **WHEN** `view.window()` is called on Linux with neither `DISPLAY` nor `WAYLAND_DISPLAY` set
- **THEN** an error is raised that mentions the missing display and suggests `view.show()` and
  `view.render(...)`, and a following `view.show()` still works

#### Scenario: Wrong prompt value
- **WHEN** a user calls `view.window(prompt="yes")`
- **THEN** an error is raised that says `prompt` must be `True`, `False` or `None`
