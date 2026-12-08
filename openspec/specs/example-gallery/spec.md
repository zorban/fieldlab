# example-gallery Specification

## Purpose

Gives students worked examples: problems from the course's problem book rebuilt with fieldlab, one
short script each, that show how to turn a problem statement into code and that check the
physics against the book's answers.

## Requirements

### Requirement: Gallery of book problems
The repository SHALL contain an `examples/` folder with one Python script per book problem, named
`zadatak_NNN.py` after the problem's number in chapters 1–2 of the problem book. The first gallery
SHALL contain these five examples, and each SHALL compute the results listed:

| Script | Problem | Sources | Results |
|---|---|---|---|
| `zadatak_004.py` | 4 | three point charges in a plane | the force on Q3, in numbers |
| `zadatak_009.py` | 9 and 47 | three point charges in 3D | E at M(a, a, a) and its magnitude; V at the origin |
| `zadatak_019.py` | 19 | a uniformly charged rod of length 2a | E at a point on the rod's axis outside the rod |
| `zadatak_027.py` | 27 and 55 | a uniformly charged circular loop | E and V on the loop's axis; where on the axis E is strongest |
| `zadatak_028.py` | 28 | a uniformly charged semicircular thread | E at M(0, 0, z) on the axis |

Where the book's answer is a formula, the example SHALL give the result as a formula in the
problem's symbols (for example Q, a, z) as well as a number for sample values. Each example SHALL
also build a view of the system that shows the bodies, field lines and the points or forces the
problem asks about.

#### Scenario: Problem 4 in numbers
- **WHEN** a student runs `python examples/zadatak_004.py`
- **THEN** it prints the force on Q3, `F = (0, -8.04e-11, 0) N`

#### Scenario: Problem 9 as a formula
- **WHEN** a student runs `python examples/zadatak_009.py`
- **THEN** it prints E at M as Q√2/(16πε₀a²)·(−1, −1, 2) and its magnitude as √3·Q/(8πε₀a²)
- **AND** it prints that V at the origin is 0

#### Scenario: Strongest field of the loop
- **WHEN** a student runs `python examples/zadatak_027.py`
- **THEN** it prints E on the axis as Q′az/(2ε₀(a² + z²)^(3/2)), V on the axis as
  Q′a/(2ε₀√(a² + z²)), and that E is strongest at z = ±a/√2

#### Scenario: Sideways field of the semicircle
- **WHEN** a student runs `python examples/zadatak_028.py`
- **THEN** the printed E at M(0, 0, z) has a y component Qa/(2π²ε₀(a² + z²)^(3/2)) and a z
  component Qz/(4πε₀(a² + z²)^(3/2))

### Requirement: Running an example
Running an example as a program (`python zadatak_NNN.py`, or VS Code's Run button) SHALL print its
results first and then open the view in the interactive window, with the prompt next to it when
run in a terminal. Because the results are printed before the window opens, they SHALL be shown
even when no window can be opened (no display, or no rendering extra installed); the window's own
error message then says why.

#### Scenario: Run from a terminal
- **WHEN** a student runs `python zadatak_019.py` in a terminal on a computer with a display
- **THEN** the terminal shows E on the rod's axis, then the window opens with the prompt next to
  it, where `view` and the system's names are available

#### Scenario: Run without a display
- **WHEN** an example is run where no window can be opened
- **THEN** its results are printed, followed by the message that says why no window opened

### Requirement: Examples can be imported
Importing an example SHALL NOT print anything or open a window. Code that imports it SHALL be able
to get the example's system, its results and its view, so that tests, notebooks and other scripts
can reuse them.

#### Scenario: Reuse in a notebook
- **WHEN** a notebook imports `zadatak_027` from the `examples/` folder
- **THEN** nothing is printed or opened, and the notebook can get the loop's system and show its
  view

### Requirement: Explanations and the book's copyright
Each example SHALL start with a short explanation in Serbian Latin: the problem's number and
chapter, the problem re-stated in our own words with its data, and what the example computes and
draws. Comments in the code SHALL also be in Serbian Latin. The examples and the index SHALL refer
to the book's problems by number and SHALL NOT copy the book's text, solutions or figures.

#### Scenario: Reading an example
- **WHEN** a student opens `zadatak_028.py`
- **THEN** its first lines say, in Serbian Latin, that it is problem 28 from chapter 1, describe the
  semicircular thread, its charge Q and radius a and where it lies, and say that the example finds
  E at M(0, 0, z)

### Requirement: Gallery index
`examples/README.md` SHALL list the examples in the course's order, in Serbian Latin. For each
example it SHALL give the problem's number, a one-line description, the fieldlab features it shows
and a picture of its view. It SHALL also say how to get and run the examples. The repository's
README and the installation guide SHALL point to the gallery.

#### Scenario: Browsing the gallery on GitHub
- **WHEN** a student opens the `examples/` folder on GitHub
- **THEN** the index shows each of the five examples with its picture and a link to its script

### Requirement: Examples are tested against the book
The test suite SHALL import every example and compare its results with the book's answers.
Formula answers SHALL be checked as formulas (equal to the book's for every allowed value of the
symbols), and numeric answers SHALL be checked to the book's three significant figures. These
checks SHALL run without the rendering tools. When the rendering tools are present, the suite SHALL
also check that each example's view builds. A test SHALL fail when an example is added to the
folder without being checked.

#### Scenario: Physics changes break the gallery
- **WHEN** a change in the physics code makes the semicircle's field wrong
- **THEN** the gallery test for `zadatak_028.py` fails and names the result that differs

#### Scenario: Running the tests without Manim
- **WHEN** the test suite runs without the rendering extra installed
- **THEN** every example's results are still checked against the book, and only the view checks are
  skipped
