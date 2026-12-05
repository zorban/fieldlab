# project-setup Specification

## Purpose

Defines how FieldLab is obtained, installed, checked and tested, so that a student or developer can
go from a fresh machine to working calculations and a rendered 3D scene.

## Requirements

### Requirement: Installable Python package
The project SHALL be a Python package named `fieldlab` that can be installed from its Git repository
with pip, and from a local checkout with uv. It SHALL support Python 3.12 and 3.13. The calculation
features SHALL need only the core dependencies (numpy, scipy, sympy). Rendering SHALL be an optional
extra named `viz` that adds Manim Community Edition.

#### Scenario: Core install from Git
- **WHEN** a user runs `pip install "fieldlab @ git+<repo-url>"` in a fresh Python 3.13 environment
- **THEN** the install succeeds without installing manim
- **AND** `import fieldlab` succeeds

#### Scenario: Install with rendering
- **WHEN** a user runs `pip install "fieldlab[viz] @ git+<repo-url>"`
- **THEN** Manim Community Edition is installed together with fieldlab

#### Scenario: Development checkout
- **WHEN** a developer runs `uv sync` in the repository root
- **THEN** a virtual environment with Python 3.13, the core dependencies, the `viz` extra and the
  development tools (pytest, ruff) is created

### Requirement: Calculations do not depend on rendering
Importing `fieldlab` and using any calculation feature SHALL NOT import manim, and SHALL work when
manim is not installed.

#### Scenario: Calculation without manim
- **WHEN** fieldlab is installed without the `viz` extra and a user builds a system and asks for `E`
- **THEN** the result is returned and no error about manim is raised

#### Scenario: Manim is not loaded by calculations
- **WHEN** a program imports `fieldlab`, builds a system and calculates `E`, `V` and a force
- **THEN** `manim` is not among the loaded modules

### Requirement: Environment check
The package SHALL provide an environment check, run as `python -m fieldlab.doctor`. It SHALL report,
one line per item, whether each of these is available: a supported Python version, numpy, scipy,
sympy, manim, ffmpeg, LaTeX and dvisvgm. Each missing item SHALL come with a one-line hint on how to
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
- **WHEN** a user with the `viz` extra, ffmpeg and LaTeX installed runs `python -m fieldlab.viz.hello`
- **THEN** a video file is written and its path is printed
- **AND** the label shows the letters č, ć, š, ž and đ correctly

#### Scenario: Manim missing
- **WHEN** a user without the `viz` extra runs `python -m fieldlab.viz.hello`
- **THEN** the command exits with a non-zero status and a message naming `fieldlab[viz]`

### Requirement: Installation guide
The repository SHALL contain an installation guide for students, written in Serbian Latin, with
separate steps for Windows, macOS and Linux. It SHALL cover installing Python 3.13, ffmpeg and a LaTeX
distribution, installing fieldlab from Git with the `viz` extra, running the environment check, and
rendering the hello world scene. It SHALL also cover using fieldlab in VS Code and in Jupyter.

#### Scenario: Student follows the guide
- **WHEN** a student follows the guide for their operating system on a clean machine
- **THEN** `python -m fieldlab.doctor --viz` reports every item as OK
- **AND** `python -m fieldlab.viz.hello` writes a video file

### Requirement: Source material stays private
The repository SHALL NOT track the `scratch/` directory, which holds the copyrighted book and exam
PDFs.

#### Scenario: Scratch directory is ignored
- **WHEN** a developer runs `git status` in a checkout that has files in `scratch/`
- **THEN** those files are not listed as untracked or staged

### Requirement: Automated tests
The repository SHALL have a pytest test suite that runs with `uv run pytest`. Physics tests SHALL run
without manim. Tests that need rendering SHALL be skipped, with a stated reason, when manim, ffmpeg or
LaTeX is not available.

#### Scenario: Test run without rendering tools
- **WHEN** the test suite runs in an environment without manim
- **THEN** all physics tests run and the rendering tests are reported as skipped
