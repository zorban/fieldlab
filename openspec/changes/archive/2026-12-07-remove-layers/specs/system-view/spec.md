# Spec Delta

## MODIFIED Requirements

### Requirement: Prompt next to the window in a terminal
When `view.window()` is called from a program running in a terminal, including VS Code's Run
button and its integrated terminal, it SHALL also open an interactive Python prompt in that
terminal while the window is open. When the program runs in Jupyter, or when the input or output
is not a terminal, it SHALL open only the window. `view.window(prompt=True)` and
`view.window(prompt=False)` SHALL override this choice. In the prompt the names of the calling
program's scope SHALL be available (for example the system and its sources) together with the
view as `view`. Commands typed there SHALL be able to compute results, change the system, and add
and remove layers of the view, and `refresh()` SHALL redraw the window from the current system and
view while keeping the camera position. The prompt's opening message SHALL say how to redraw, how
to remove layers (`view.remove(...)`, `view.clear()`) and how to close the window. `exit()` in the
prompt SHALL close the window, and closing the window SHALL end the prompt; in both cases
`window()` then returns. The prompt SHALL need IPython: when IPython is not installed and a prompt
would be opened, the window SHALL open alone and a one-line message SHALL say how to install
IPython.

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
