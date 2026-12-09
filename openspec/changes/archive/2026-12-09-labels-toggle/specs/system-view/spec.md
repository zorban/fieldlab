## MODIFIED Requirements

### Requirement: Mouse and keyboard in the window
In a 3D view, dragging with the left mouse button SHALL turn the camera around the scene,
dragging with the middle button SHALL move the scene, and the scroll wheel SHALL zoom. In a
cross-section the plane SHALL stay face-on: dragging with the left mouse button SHALL move the
plane and the scroll wheel SHALL zoom. In both, the key `r` SHALL restore the starting view and the
key `q` SHALL close the window, as SHALL the window's close button. The key `a` SHALL turn the axes
off when they are shown and on when they are not, keeping the camera position, and SHALL set
`view.axes` to match, so that the prompt, a later `refresh()` and later output draw what the window
shows. The key `l` SHALL do the same for the legend and `view.legend`, and the key `n` for the
body names and `view.labels`. The title and the legend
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

### Requirement: Prompt next to the window in a terminal
When `view.window()` is called from a program running in a terminal, including VS Code's Run
button and its integrated terminal, it SHALL also open an interactive Python prompt in that
terminal while the window is open. When the program runs in Jupyter, or when the input or output
is not a terminal, it SHALL open only the window. `view.window(prompt=True)` and
`view.window(prompt=False)` SHALL override this choice. In the prompt the names of the calling
program's scope SHALL be available (for example the system and its sources) together with the
view as `view`. Commands typed there SHALL be able to compute results, change the system, add
and remove layers of the view and turn its axes, legend and body names off and on (`view.axes = False`, `view.legend = False`,
`view.labels = False`), and `refresh()`
SHALL redraw the window from the current system and view while keeping the camera position. The
prompt's opening message SHALL say how to redraw, how to remove layers (`view.remove(...)`,
`view.clear()`), how to turn the axes, the legend and the names off (`view.axes = False`, `view.legend = False`,
`view.labels = False`, or the keys `a`, `l` and `n`) and how to close the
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
