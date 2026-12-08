# Proposal

## Why

FieldLab can now compute E, V and forces for every chapter 1–2 source and draw them, but a
student has only one worked example (problem 4 in the README and the installation guide) to learn
from. Phase 3 of the roadmap is the first version students can try: a small gallery of book
problems rebuilt in code. It shows students how to turn a problem statement into code, and its
tests check the physics against the book's answers.

## What Changes

- A new `examples/` folder in the repository with five Python scripts. Each one rebuilds a problem
  from chapters 1–2 of the problem book (*Zbirka zadataka iz Osnova elektrotehnike, I deo*),
  numbered as in the book:
  - `zadatak_004.py`: three point charges in a plane and the force on Q3, in numbers.
  - `zadatak_009.py`: three point charges in 3D (problem 9, with problem 47). It finds E at
    M(a, a, a) and its magnitude, and V at the origin, as formulas in Q and a.
  - `zadatak_019.py`: a uniformly charged rod of length 2a, and E on its axis as a formula in x₀.
  - `zadatak_027.py`: a charged circular loop (problem 27, with problem 55). It finds E and V on
    the axis, and where on the axis the field is strongest (z = ±a/√2).
  - `zadatak_028.py`: a charged semicircular thread, and E at M(0, 0, z), including the sideways
    y component.
- Each script is short and has explanations in Serbian Latin. It prints its results and, when run,
  opens the interactive window with the prompt. The parts can be imported (system, results, view)
  without opening anything.
- `examples/README.md`, an index in Serbian Latin. It lists the five examples in course order,
  each with a picture, what it shows and which fieldlab features it uses.
- Tests that import each example and compare its results with the book's answers. Formula answers
  are compared as formulas, and numbers to three significant figures. Each example's view must
  also build.
- The README, the installation guide and the roadmap point to the gallery. The version goes up.
- The examples re-state each problem's data in our own words and refer to it by number. No book
  text or figures are copied.

## Capabilities

### New Capabilities
- `example-gallery`: the `examples/` gallery of book problems rebuilt with fieldlab. Covers what
  each example contains and how it runs, the index, the tests against the book's answers, and the
  rule against copying the book.

### Modified Capabilities
None. The gallery only uses the existing physics and view behaviour, and the docs change is a
pointer that the existing requirements already allow.

## Impact

- New: `examples/` (five scripts, `README.md`, `slike/` with one PNG per example),
  `tests/test_gallery.py` (physics, runs without Manim) and gallery view tests in `tests/viz/`.
- New: `scripts/gallery_images.py`, which re-renders the index pictures.
- Changed: `README.md`, `docs/instalacija.md`, `docs/idea.md` (roadmap), and the version in
  `pyproject.toml` / `uv.lock`.
- No changes to the `fieldlab` package API. If writing an example shows a gap in the API, the gap
  is raised as a question rather than worked around in the example.
