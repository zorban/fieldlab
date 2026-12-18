# fieldlab-online Specification

## Purpose
Lets a student write and run a FieldLab program on a web page, see its results and turn its picture,
without installing anything and without their program leaving their browser.

## Requirements

### Requirement: Page that needs no installation
The page SHALL be reachable at a public address without an account or a password, and SHALL work in
current versions of Chrome, Edge, Firefox and Safari, on a computer and on a phone. Its own texts
SHALL be in Serbian Latin. On a narrow screen the editor, the output and the picture SHALL be placed
one below another, with no sideways scrolling of the page. If the browser cannot run the page, the
page SHALL say so and link to the installation guide.

#### Scenario: First visit
- **WHEN** a student opens the page for the first time
- **THEN** they see an editor with a short working program in it and can edit it at once, while the
  page shows that Python is still loading

#### Scenario: On a phone
- **WHEN** the page is opened on a screen 390 pixels wide
- **THEN** the Run button, the output and the picture can all be reached by scrolling down only

#### Scenario: Loading fails
- **WHEN** Python cannot be downloaded, for example because the connection drops
- **THEN** the page says that loading failed and offers to try again, and the program in the editor
  is kept

### Requirement: Running a program
Pressing Run, or Ctrl+Enter (Cmd+Enter on a Mac) in the editor, SHALL run the program in the editor as
a script, as `python program.py` would: `__name__` SHALL be `"__main__"`, and nothing from an earlier
run, such as a variable or a changed `fieldlab.settings` value, SHALL remain. Run pressed while Python is
still loading SHALL run the program as soon as it is ready. The page SHALL stay usable while a program
runs. Output of a new run SHALL replace the output and pictures of the one before.

#### Scenario: The README's first program
- **WHEN** the student runs the README's first program
- **THEN** the output shows `F = (0, -8.04e-11, 0) N` and the picture shows the three charges with
  their names, the field lines and the force on Q₃

#### Scenario: Each run starts clean
- **WHEN** a program sets `a = 1` and `fieldlab.settings.theme = "print"`, and the next one only
  prints `a`
- **THEN** the second run reports that `a` is not defined, and a view in a later run is drawn on black

#### Scenario: Same results as on a computer
- **WHEN** each of the five gallery examples is run on the page
- **THEN** its printed lines are the same as those of the installed FieldLab of the same version

### Requirement: Stopping a program
While a program runs, the page SHALL offer Stop. Stop SHALL end the program whatever it is doing,
keep what it has printed, and leave the page ready for another run without reloading it. The page SHALL
show at most the first 100 000 characters a run prints and say when the rest is left out.

#### Scenario: Endless loop
- **WHEN** the student runs `while True: print(1)` and presses Stop
- **THEN** the program ends, the page still responds, and the next program runs correctly

### Requirement: Errors a student can use
When a program fails, the page SHALL show the output printed before the error, the error's type and
message, and the number and text of the line of the student's program where it happened, and SHALL mark that
line in the editor. It SHALL NOT show lines from inside FieldLab or other libraries unless the student
asks for the full report. FieldLab's warnings SHALL be shown with the output.

#### Scenario: A mistake in a call
- **WHEN** line 4 of the program calls `System().view()` with no sources
- **THEN** the page shows the message that the system has no sources to draw and names line 4, without
  lines from FieldLab's own files

#### Scenario: A syntax error
- **WHEN** the program has a missing bracket
- **THEN** the page shows the syntax error with its line number, and nothing is run

### Requirement: Pictures on the page
In a program run on the page, `view.window()` and `view.show()` SHALL both show the view on the page
and return at once. If a program shows several views, each SHALL be available, in the order they were
shown. The picture SHALL show what the installed FieldLab draws for the same view: bodies, every kind
of layer with its width and opacity, axes with ticks and unit, names, legend and title, in the view's
alphabet, text size and theme. Positions, shapes, colours and texts SHALL be those of the installed
FieldLab; lettering and shading can differ. `view.render(...)` and `view.scene_class()` SHALL raise an error
that says files and videos need FieldLab installed on a computer, with a link to the guide.

#### Scenario: All gallery views
- **WHEN** each gallery example is run on the page
- **THEN** its picture shows the same bodies, layers, axes, names, legend and title as the example's
  picture in `examples/slike/`

#### Scenario: Print theme and Latin text
- **WHEN** a program shows `s.view(theme="print", alphabet="latin")` with field lines
- **THEN** the picture has a white background and the legend is in Serbian Latin

#### Scenario: Two views
- **WHEN** a program shows a 3D view and then a cross-section
- **THEN** the student can switch between both pictures

#### Scenario: Asking for a video
- **WHEN** a program calls `view.render("slika.mp4")`
- **THEN** the error says that this needs FieldLab on a computer and links to the installation guide,
  and the results printed before it are still shown

### Requirement: Moving the picture
With a mouse, the picture SHALL behave as the window of `view.window()` does: in 3D, left drag turns
the camera around the scene, middle or right drag moves the scene and scrolling zooms; in a
cross-section, dragging moves the plane, which is never tilted, and scrolling zooms about the mouse.
With touch, one finger SHALL do what left drag does and two fingers SHALL zoom and move. Names, tick
values, the legend and the title SHALL stay upright and readable at any angle. Buttons SHALL go back to
the starting view and turn the axes, legend, names and title off and on; while the picture has the
focus, the keys `r`, `a`, `l`, `n` and `t` SHALL do the same. Scrolling the page SHALL still work when
the mouse or finger is outside the picture.

#### Scenario: Turning a 3D picture
- **WHEN** the student drags across a 3D picture and presses the button for the starting view
- **THEN** the scene turns with the mouse, names stay upright, and the picture returns to its first
  angle

#### Scenario: Cross-section stays flat
- **WHEN** the student drags a cross-section
- **THEN** the plane moves with the mouse and is still seen face-on

#### Scenario: Typing is not a command
- **WHEN** the student types the letter `a` in the editor
- **THEN** the letter appears in the program and the axes stay as they were

### Requirement: Examples on the page
The page SHALL offer every example of the gallery by its number and title, taken from the gallery
itself so that a new example appears without changing the page. Opening an example SHALL put its
program in the editor unchanged. If the program in the editor was edited, the page SHALL let the student get it
back after opening an example.

#### Scenario: Opening an example
- **WHEN** the student chooses problem 27
- **THEN** the editor has the text of `examples/zadatak_027.py`, and running it shows its results and
  its cross-section

#### Scenario: Own program is not lost
- **WHEN** the student has edited a program and opens an example by mistake
- **THEN** one action on the page brings their program back

### Requirement: The program stays with the student
The program in the editor SHALL be kept in the browser and be there on the next visit. Programs, output
and pictures SHALL NOT be sent to any server, and the page SHALL NOT set cookies or use analytics. The
page SHALL say that programs run in the student's own browser.

#### Scenario: Coming back
- **WHEN** a student edits a program, closes the page and opens it again in the same browser
- **THEN** the edited program is in the editor

#### Scenario: Network traffic of a run
- **WHEN** a program is run after the page has loaded
- **THEN** no request leaves the browser that contains the program or its output

### Requirement: Finding the page
`README.md` SHALL link to the page in its table of contents, and the installation guide SHALL offer it
before the installation steps as the way to try FieldLab first. The page SHALL link to the installation
guide, the drawing guide and the repository, and SHALL show the version of FieldLab it runs.

#### Scenario: From the README
- **WHEN** a student opens the repository on GitHub
- **THEN** a link to FieldLab online is in the table of contents under the animation
