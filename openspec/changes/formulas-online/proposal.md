# Proposal

## Why

Formulas are the hardest part of FieldLab online's output to read. Problem 28 prints
`Q·a/(2·π^2·(a^2 + z^2)^(3/2)·ε₀)`, which a student has to decode before comparing it with the book.
The page already has KaTeX for the names in the picture, and every result already gives LaTeX, so
the output can show results the way the book prints them.

## What Changes

- **Results on the page are typeset.** Where a program prints a result, the output shows it as a
  formula with fractions, roots and powers, and its number as `3.18 · 10²` with the unit. Programs
  and examples do not change, and `print(f"{label}: {result}")` works as it is.
- **sympy expressions too.** What a program works out from a result with sympy, such as the solutions
  in problem 27, is typeset when printed, also inside a list. Otherwise `[-sqrt(2)*a/2, sqrt(2)*a/2]`
  stands between two formulas.
- **The text stays underneath.** Copying a formula gives the line that the installed FieldLab
  prints. Text that a program has changed, very long formulas, and formulas after the first 200 of a
  run are shown as text, as now.
- **Wide formulas** put the number in a second line, and scroll on their own if that is not enough, so the page never scrolls sideways on a phone.
- **`latex()` follows the book**: `16 π ε₀ a²` instead of `16 · ε₀ · a² · π`, `Q'` instead of
  `Q_prime` as a subscript, at most six digits for decimal numbers, no `· 10⁰`, conditions written
  as `|x| ≤ a`, and parameters with longer names in upright letters. A result in a Jupyter notebook
  also gets its unit when it depends on a free variable, and the note when it has no closed form.
- Version 0.12.0.dev0, so that `pip` installs the new `latex()` in other projects.

## Non-goals

- Changing what `print` gives on a computer. `Q_prime` stays `Q_prime` in text.
- Typesetting anything else, such as sympy's matrices, FieldLab results printed inside a list, or
  error messages.
- A switch between formulas and text, and a button that copies LaTeX. `print(E.latex())` gives it.
- Vector arrows and unit vectors: a vector stays `E = (x, y, z)`, as in the text.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `fieldlab-online`: new requirements for typeset results, for sympy expressions and for copying; the scenarios of
  "Running a program" that name the printed text now speak of the results' text.
- `symbolic-results`: new requirement for the notation of a result's LaTeX.

## Impact

- `src/fieldlab/printing.py` (the LaTeX printer), `src/fieldlab/results.py` (one LaTeX form of a
  whole result, and a way to learn which results were turned into text).
- `web/runner.py`, `web/page.js`, `web/style.css`, and a new module `web/output.js`.
- Tests: `tests/test_printing.py`, `tests/test_results.py`, `tests/test_online_runner.py`,
  `tests/online/`.
- `pyproject.toml`, `uv.lock`, `docs/backlog.md`.
- No new dependency and no larger download of libraries: KaTeX and its fonts are already in
  `web/vendor/`.
