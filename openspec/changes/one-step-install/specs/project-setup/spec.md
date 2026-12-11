## ADDED Requirements

### Requirement: One-step installer
The repository SHALL contain an installer for Windows and one for macOS and Linux. On a machine
without Python it SHALL install uv, Python 3.13, fieldlab with the `viz` extra, IPython and what
drawing needs, including LaTeX, and SHALL create a project folder with the starter files.
It SHALL finish by rendering the hello world scene, and SHALL report success only when that works.
It SHALL ask for administrator rights only for system packages on Linux that are missing. On Windows and macOS
it SHALL NOT need a compiler, and on macOS it SHALL NOT need Homebrew.
Messages SHALL be in Serbian. When a step fails, it SHALL say which one, show the end of the log and
exit with a non-zero status.

#### Scenario: Clean machine
- **WHEN** a student runs the installer on a supported system without Python and LaTeX
- **THEN** the folder `fieldlab-project` in the home folder has a Python 3.13 environment with
  fieldlab, manim and IPython
- **AND** `uv run python -m fieldlab.doctor --viz` in that folder reports every item as OK

#### Scenario: Mac without developer tools
- **WHEN** a student runs the installer on a Mac without Xcode's command line tools and Homebrew
- **THEN** it finishes without asking for a password and without compiling anything

#### Scenario: Running it again
- **WHEN** the installer is run again with a newer fieldlab wheel
- **THEN** the project uses the newer fieldlab, and the student's own files are unchanged

#### Scenario: Another project
- **WHEN** the installer is run with a folder name
- **THEN** a project with that name is created next to the first one, which is unchanged

#### Scenario: A step fails
- **WHEN** fieldlab cannot be downloaded
- **THEN** the installer names the step, shows the end of the log and exits with a non-zero status

### Requirement: Bundle for students
A script in the repository SHALL write one zip file with the installers, short instructions in
Serbian Latin, the built fieldlab wheel and the pycairo wheels for macOS. Installing from the bundle SHALL NOT need access to the
fieldlab repository.

#### Scenario: Install without repository access
- **WHEN** a student without access to the repository unpacks the bundle and runs the installer
- **THEN** fieldlab is installed from the wheel in the bundle

### Requirement: Starter files
`python -m fieldlab.start` SHALL write into the current folder a first program, `my_problem.py`,
and a folder `examples` with the gallery's examples, and print what it wrote. It SHALL NOT change a
file that already exists. It SHALL work from an installed wheel, without the repository.

#### Scenario: New folder
- **WHEN** a student runs `python -m fieldlab.start` in an empty folder
- **THEN** `my_problem.py` and `examples/zadatak_004.py` exist and run

#### Scenario: Student's work is kept
- **WHEN** `my_problem.py` has been edited and `python -m fieldlab.start` is run again
- **THEN** the edited file is unchanged

### Requirement: TinyTeX is found without PATH
Drawing and the environment check SHALL find a TinyTeX in its default folder that has the packages
Manim needs, even when it is not on PATH. A TinyTeX without those packages SHALL NOT take the place
of a LaTeX that is on PATH.

#### Scenario: Right after the installer
- **WHEN** TinyTeX was just installed and a program draws a view from a terminal opened before that
- **THEN** the view is drawn with TinyTeX

#### Scenario: TinyTeX made for something else
- **WHEN** a TinyTeX without `standalone` and `dvisvgm` is installed and another LaTeX is on PATH
- **THEN** the LaTeX on PATH is used

### Requirement: Drawing for any user name
Drawing SHALL work for every user name and project folder that Windows allows, including names with
spaces, names that Windows shortens (`RUNNER~1`) and names with letters such as đ and ć.

#### Scenario: Serbian letters in the user name
- **WHEN** a Windows user called `Đorđe Šćepanović` installs FieldLab and draws a view
- **THEN** the picture is written

## MODIFIED Requirements

### Requirement: Environment check
The package SHALL provide an environment check, run as `python -m fieldlab.doctor`. It SHALL report,
one line per item, whether each of these is available: a supported Python version, numpy, scipy,
sympy, manim, LaTeX and dvisvgm. Each missing item SHALL come with a one-line hint on how to
fix it. The command SHALL exit with a non-zero status when a core item (Python, numpy, scipy, sympy)
is missing. Missing rendering items SHALL be reported as warnings, and SHALL cause a non-zero exit only
when the command is run with `--viz`.

#### Scenario: Everything present
- **WHEN** a user runs `python -m fieldlab.doctor` on a machine with all items installed
- **THEN** every item is reported as OK and the exit status is 0

#### Scenario: Rendering tools missing
- **WHEN** manim is not installed and the user runs `python -m fieldlab.doctor`
- **THEN** manim is reported as missing with a hint to install `fieldlab[viz]`
- **AND** the exit status is 0
- **AND** running `python -m fieldlab.doctor --viz` exits with a non-zero status

### Requirement: 3D hello world scene
The package SHALL provide a demonstration scene, run as `python -m fieldlab.viz.hello`, that renders
with Manim CE a short 3D scene containing coordinate axes, a red positive charge, a blue negative
charge and an on-screen LaTeX label in Serbian Latin that uses the letters č, ć, š, ž and đ. It SHALL
render at low quality by default, write a video file, and print the path of that file. If manim is not
installed, it SHALL exit with a message that tells the user to install `fieldlab[viz]`, not with a raw
import traceback.

#### Scenario: Successful render
- **WHEN** a user with the `viz` extra and LaTeX installed runs `python -m fieldlab.viz.hello`
- **THEN** a video file is written and its path is printed
- **AND** the label shows the letters č, ć, š, ž and đ correctly

#### Scenario: Manim missing
- **WHEN** a user without the `viz` extra runs `python -m fieldlab.viz.hello`
- **THEN** the command exits with a non-zero status and a message naming `fieldlab[viz]`

### Requirement: Installation guide
The repository SHALL contain an installation guide for students, written in Serbian Latin. It SHALL
start with the one-step installer for Windows, macOS and Linux, and SHALL also give the manual
steps for each of them: installing Python 3.13 and a LaTeX distribution, installing fieldlab with
the `viz` extra, running the environment check, and rendering the hello world scene. It SHALL cover
starting a second project, updating and removing FieldLab, and using fieldlab in VS Code and in
Jupyter.

#### Scenario: Student follows the guide
- **WHEN** a student follows the guide for their operating system on a clean machine
- **THEN** `python -m fieldlab.doctor --viz` reports every item as OK
- **AND** `python -m fieldlab.viz.hello` writes a video file

### Requirement: Automated tests
The repository SHALL have a pytest test suite that runs with `uv run pytest`. Physics tests SHALL run
without manim. Tests that need rendering SHALL be skipped, with a stated reason, when manim or
LaTeX is not available.

#### Scenario: Test run without rendering tools
- **WHEN** the test suite runs in an environment without manim
- **THEN** all physics tests run and the rendering tests are reported as skipped
