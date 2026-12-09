## MODIFIED Requirements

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
