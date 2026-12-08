# Design

## Context

- The book is `scratch/exams/zbirka_oet1_part1.pdf` (private, never committed). Problems 4, 9, 19,
  27 and 28 are in chapter 1 and problems 47 and 55 in chapter 2. Most answers are formulas in Q, a
  and a coordinate, so most examples need fieldlab's formula results.
- A trial run while planning (a scratch script, not committed) showed that fieldlab already gives
  every answer:
  - **4:** `F = (0, -8.04e-11, 0) N`.
  - **9:** `E = (-√2·Q/(16πε₀a²), -√2·Q/(16πε₀a²), √2·Q/(8πε₀a²))` and `|E| = √3·Q/(8πε₀a²)`.
  - **47:** `V = 0`.
  - **19:** `E_x = Q/(8πε₀a)·(1/|a − x0| − 1/|a + x0|)`. This equals the book's
    Q·sgn(x0)/(4πε₀(x0² − a²)) for |x0| > a.
  - **27:** `E_z = Q′az/(2ε₀(a² + z²)^(3/2))`. Setting dE_z/dz = 0 gives z = ±a/√2.
  - **55:** `V = Q′a/(2ε₀√(a² + z²))`.
  - **28:** with the semicircle at y < 0, as in the book's figure, that is `Arc(a, (180°, 360°))`.
    It gives `E = (0, Qa/(2π²ε₀(a² + z²)^(3/2)), Qz/(4πε₀(a² + z²)^(3/2)))`.
- In the same trial, `view().field_lines().equipotentials().point(...)` built for all five
  systems in under half a second each. A marked point outside the automatic region raises an
  error, so each example marks only points inside it or passes `region=`.
- `view.window()` takes its prompt names from the calling function's globals and locals. When
  there is no display it raises `DisplayError`; without Manim, `s.view()` raises an error naming
  `fieldlab[viz]`.
- `media/` is ignored by Git, so the index's pictures have to live elsewhere.

## Goals / Non-Goals

**Goals:**
- Five scripts that students can read top to bottom and copy as a starting point.
- One test file that pins each example to the book's answers, run without Manim.
- An index that looks good on GitHub.

**Non-Goals:**
- New fieldlab API. If an example needs something fieldlab doesn't have, that is raised as a
  question, not hidden in the example.
- Notebooks, or shipping the examples inside the installed package (the user chose scripts in the
  repo).
- Problems from chapter 3 onwards, and the handwritten exams.
- An English version of the explanations.

## Decisions

### D1. The same four functions in every script

Each script has:
- `make_system()`: builds the system and returns it with the sources the problem names (for
  example `s, q3`).
- `results(...)`: returns a dict from a short Serbian label (`"Sila na Q3"`) to a fieldlab result.
- `make_view(...)`: returns the view.
- `main()`: prints `label: result` for each result, then calls `make_view(...).window()`.

It ends with `if __name__ == "__main__": main()`.

- Because the four functions have the same names in every script, each one reads the same way,
  and tests and notebooks can import the parts they need. Nothing runs on import, which the spec
  requires.
- The signatures differ, because the problems have different named sources. The tests call each
  example explicitly, so no shared interface is needed.
- `main()` keeps `s`, the named sources and `view` as local variables. The window's prompt then
  offers them under the names the student read in the code.
- The names are English (`make_system`, `results`), like fieldlab's API (`System`, `view`). Only the
  explanations and comments are in Serbian Latin.
- Alternative: a single `solve()` that returns everything. Rejected: it is harder to read and to
  reuse just the system.

### D2. Formula answers use `Param`, numeric ones stay numeric

- **Numbers:** problem 4 has numbers in the book, so it stays numeric, exactly as in the README and
  the installation guide.
- **Formulas:** problems 9, 19, 27 and 28 are stated in symbols. They use `Param("Q", 1 * nC)` and
  `Param("a", 10 * cm)`; problem 27 uses `Param("Q_prime", 1 * nC / m)`.
- **Points on an axis:** the coordinate along the axis is a `Var` (`x0`, `z`). Each printed result
  is then a formula, and the example also prints a value at a sample point (for example
  `E(z=a/2)`), so the student sees a number with a unit.
- **Sample values:** they are ours, not the book's, and the explanation says so.

### D3. The rod's formula is explained, not reshaped

- **The difference:** fieldlab prints the rod's field with |a − x0| and |a + x0|, while the book
  writes Q·sgn(x0)/(4πε₀(x0² − a²)).
- **What the example does:** it prints fieldlab's formula, then the value at x0 = 2a and at
  x0 = −2a, and its comments say that outside the rod both forms are equal. The test checks this
  equality.
- **Alternative rejected:** adding sign assumptions to `Var` so that the formula simplifies. That
  is new API and out of scope; the design notes it as possible future work.

### D4. Problem 27's maximum is found with sympy, in the example

- **How:** `E = s.E(at=(0, 0, z))`, then `sympy.solve(sympy.diff(E.z.formula, z.expr), z.expr)`
  gives ±a/√2, and substituting back gives E_max = √3·Q′/(9ε₀a).
- **Why in the example:** this shows the student that fieldlab's results are ordinary sympy
  formulas they can keep working with, the same step the book takes by hand.
- **Readability:** sympy is already a core dependency, and the example comments each step.

### D5. Views

All views keep the default look (Cyrillic on-screen text, quiet field) and add the layers that
answer the problem:

| Example | Title (Cyrillic) | Layers |
|---|---|---|
| 004 | "Задатак 4" | field lines, the force on Q3 |
| 009 | "Задатак 9" | 3D view: field lines, point M, the field vector at M |
| 019 | "Задатак 19" | cross-section z = 0: field lines, equipotentials, point P at x0 = 1.5a, the field vector at P |
| 027 | "Задатак 27" | cross-section x = 0, through the axis: field lines, equipotentials, the two points of strongest field marked |
| 028 | "Задатак 28" | 3D view: field lines, points at z = 0 and z = a, the field vectors there |

The exact layers may be tuned while reviewing the pictures, as long as they still show what the
problem asks for.

### D6. Index pictures live in `examples/slike/`

- **The script:** `scripts/gallery_images.py` imports each example and calls
  `make_view(...).render("examples/slike/zadatak_NNN.png", quality="medium")`. `show()` only makes
  a low-quality preview, which is too coarse for the index.
- **Committing them:** the pictures are committed so that the index shows them on GitHub. They
  are preview-quality PNGs; their size is checked when they are first made.
- **When to re-run:** after a change to the look or to an example. The tests check that every
  example has a picture, but not that the picture is up to date: comparing pixels across machines
  is fragile, and the Cairo baseline already guards the look.

### D7. Tests

- **`tests/test_gallery.py`** loads each script with `importlib.util.spec_from_file_location`,
  because `examples/` is not a package. It runs without Manim.
- **Book answers:** each example's test writes the book's answer as a sympy expression in
  positive symbols Q, a, ε₀ (and Q′).
- **Formula check:** the test replaces the result's Params and Vars with those symbols and requires
  `simplify(result − book) == 0`. For the rod, it substitutes x0 = a + t and x0 = −(a + t) with
  t > 0, so that the absolute values resolve. Numeric answers are compared at `rel=1e-3`.
- **Coverage guard:** a test lists `examples/zadatak_*.py` and fails if any example has no test, or
  no picture in `examples/slike/`.
- **`tests/viz/test_gallery_views.py`** (marked `viz`): each example's view computes, and `main()`
  prints the expected lines. For the `main()` check, `View.window` is monkeypatched to do nothing.
- **Imports stay light:** importing an example must not import manim. This is checked the same way
  as `tests/test_core_without_manim.py`.

### D8. Docs and version

- **`examples/README.md`** (Serbian Latin) lists the examples in course order (4, 9, 19, 27, 28),
  each with a picture, a line on what it shows and the fieldlab features it uses. It ends with a
  "how to get and run" section: download the folder from GitHub or clone the repo, then run
  `python zadatak_004.py`.
- **Pointers:** `README.md` and `docs/instalacija.md` get a short "Examples" / "Primeri" pointer,
  and `docs/idea.md` marks phase 3.
- **Version:** goes to `0.6.0.dev0`, as each earlier phase did.

### D9. Field lines around every dot of a cut ring (found while making the pictures)

- **The bug:** problem 27's picture is the cross-section x = 0 through the ring's axis, where the
  ring is two dots, at y = ±a. Field lines started only around one of them. `_candidates` in
  `viz/geometry/lines.py` seeded only around the strongest dot of a body. That breaks the existing
  visual-layers requirement that lines start evenly spread around the body, for any ring or arc cut
  through its axis.
- **The fix:** the seeds are split between all of the body's charged dots in proportion to their
  weight (largest remainder), each dot getting its share evenly around it. A point charge or a
  cut ball is one dot, so its seeds are unchanged, and the Cairo baseline does not move.
- **Scope:** no spec changes, because the requirement already says this. The user chose to fix it
  in this change rather than draw problem 27 in 3D.

## Risks / Trade-offs

- [The book's wording leaks into the explanations] → The explanations re-state only the setup and
  data (what charge, what shape, where, what is asked) in our own words, with no sentences, figures
  or solution steps from the book. This is reviewed by reading each header against the rule in the
  spec.
- [sympy simplification is slow or fails to reach 0 for an equal formula] → The tests use positive
  symbols. If `simplify` still fails, the test falls back to comparing at several random positive
  values (to 1e-9) and says so in a comment.
- [The pictures go stale after a look change] → `scripts/gallery_images.py` is a single command,
  and its docstring, like `render_review.py`'s, says when to run it.
- [Students download one script without the rest of the folder] → Each script is self-contained:
  it imports only fieldlab and sympy, never another example.

## Open Questions

- Should `Var` take sign assumptions (for example `Var("x0", positive=True)`), so that problem 19
  prints the book's simpler form? This is not needed for this change, and can be proposed after
  students have tried the gallery.
- fieldlab's `sqrt` of a plain number returns a float, so `a / sqrt(2)` turns a formula's √2 into
  0.7071…. `zadatak_027.py` writes the point a/√2 as `sqrt(a**2 / 2)`, which stays exact, and
  explains why in a comment. Should `sqrt(2)` (and the other math helpers) stay exact when the
  number is an integer? This was found while writing the example; it does not change this change's
  scope.
