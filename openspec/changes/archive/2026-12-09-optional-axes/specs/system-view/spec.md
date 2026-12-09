# Spec Delta

## MODIFIED Requirements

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

### Requirement: Mouse and keyboard in the window
In a 3D view, dragging with the left mouse button SHALL turn the camera around the scene,
dragging with the middle button SHALL move the scene, and the scroll wheel SHALL zoom. In a
cross-section the plane SHALL stay face-on: dragging with the left mouse button SHALL move the
plane and the scroll wheel SHALL zoom. In both, the key `r` SHALL restore the starting view and the
key `q` SHALL close the window, as SHALL the window's close button. The key `a` SHALL turn the axes
off when they are shown and on when they are not, keeping the camera position, and SHALL set
`view.axes` to match, so that the prompt, a later `refresh()` and later output draw what the window
shows. The title and the legend SHALL NOT move or scale with the camera.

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

### Requirement: Prompt next to the window in a terminal
When `view.window()` is called from a program running in a terminal, including VS Code's Run
button and its integrated terminal, it SHALL also open an interactive Python prompt in that
terminal while the window is open. When the program runs in Jupyter, or when the input or output
is not a terminal, it SHALL open only the window. `view.window(prompt=True)` and
`view.window(prompt=False)` SHALL override this choice. In the prompt the names of the calling
program's scope SHALL be available (for example the system and its sources) together with the
view as `view`. Commands typed there SHALL be able to compute results, change the system, add
and remove layers of the view and turn its axes off and on (`view.axes = False`), and `refresh()`
SHALL redraw the window from the current system and view while keeping the camera position. The
prompt's opening message SHALL say how to redraw, how to remove layers (`view.remove(...)`,
`view.clear()`), how to turn the axes off (`view.axes = False` or the key `a`) and how to close the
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
