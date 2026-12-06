# Spec Delta

## ADDED Requirements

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
key `q` SHALL close the window, as SHALL the window's close button. The title and the legend SHALL
NOT move or scale with the camera.

#### Scenario: Turning a 3D view
- **WHEN** the user drags with the left mouse button across a 3D view
- **THEN** the scene is seen from a different angle, while the legend stays where it was

#### Scenario: Zooming a cross-section
- **WHEN** the user scrolls up over a cross-section and then drags with the left mouse button
- **THEN** the plane is shown larger and moves with the mouse, and it is never tilted

#### Scenario: Back to the start
- **WHEN** the user has turned or zoomed the view and presses `r`
- **THEN** the view is shown as it was when the window opened

### Requirement: Prompt next to the window in a terminal
When `view.window()` is called from a program running in a terminal, including VS Code's Run
button and its integrated terminal, it SHALL also open an interactive Python prompt in that
terminal while the window is open. When the program runs in Jupyter, or when the input or output
is not a terminal, it SHALL open only the window. `view.window(prompt=True)` and
`view.window(prompt=False)` SHALL override this choice. In the prompt the names of the calling
program's scope SHALL be available (for example the system and its sources) together with the
view as `view`. Commands typed there SHALL be able to compute results, change the system and add
layers to the view, and `refresh()` SHALL redraw the window from the current system and view while
keeping the camera position. `exit()` in the prompt SHALL close the window, and closing the window
SHALL end the prompt; in both cases `window()` then returns. The prompt SHALL need IPython: when
IPython is not installed and a prompt would be opened, the window SHALL open alone and a one-line
message SHALL say how to install IPython.

#### Scenario: Terminal session
- **WHEN** a student runs `python zadatak_004.py` in a terminal and the script calls
  `view.window()`
- **THEN** a window opens and the terminal shows a prompt in which `s.force_on(q3)` prints the force

#### Scenario: Adding a layer from the prompt
- **WHEN** the student types `view.equipotentials()` and then `refresh()` in the prompt
- **THEN** the window shows the equipotential lines as well, seen from the same camera angle as
  before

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
