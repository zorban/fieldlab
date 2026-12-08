# Tasks

## 1. Test scaffolding and the first example

- [x] 1.1 Create `tests/test_gallery.py` with the loader (`importlib.util.spec_from_file_location` on `examples/zadatak_NNN.py`), the formula helper (D7: Params and Vars replaced by positive symbols, `simplify(result − book) == 0`, with a fallback to random positive values) and the coverage guard (every `examples/zadatak_*.py` has a test and a picture in `examples/slike/`); verify by running pytest: the guard passes on the empty folder, and a throw-away example without a test makes it fail
- [x] 1.2 Write `examples/zadatak_004.py` (D1, D2: numeric; D5 view): a header in Serbian Latin that re-states problem 4 of chapter 1 in our own words, `make_system()`, `results()`, `make_view()`, `main()`; add its test: `F = (0, -8.04e-11, 0) N` to `rel=1e-3`, importing it prints nothing and does not import manim; verify with pytest and by running `python examples/zadatak_004.py` (prints the force, opens the window)
  - Note: the picture half of the coverage guard fails from here until task 3.3 makes the pictures; the test half passes

## 2. The other four examples

- [x] 2.1 Write `examples/zadatak_009.py` (problems 9 and 47, `Param` Q and a): E at M(a, a, a), |E| and V at the origin; test against the book: E = √2·Q/(16πε₀a²)·(−1, −1, 2), |E| = √3·Q/(8πε₀a²), V = 0; verify with pytest
- [x] 2.2 Write `examples/zadatak_019.py` (D3): E on the rod's axis as a formula in `Var("x0")`, with values at x0 = ±2a, and comments saying that outside the rod fieldlab's form equals the book's; test that E_x = Q·sgn(x0)/(4πε₀(x0² − a²)) for x0 = a + t and x0 = −(a + t), t > 0, and that E_y = E_z = 0; verify with pytest
- [x] 2.3 Write `examples/zadatak_027.py` (problems 27 and 55, D4): E and V on the axis as formulas in `Var("z")`, the points of strongest field found with sympy, and E_max; test E_z = Q′az/(2ε₀(a² + z²)^(3/2)), V = Q′a/(2ε₀√(a² + z²)), z_max = ±a/√2 and E_max = √3·Q′/(9ε₀a); verify with pytest
- [x] 2.4 Write `examples/zadatak_028.py` (`Arc(a, (180°, 360°))`, the semicircle at y < 0 as in the book's figure): E at M(0, 0, z) as a formula, and its values at z = 0 and z = a; test E = (0, Qa/(2π²ε₀(a² + z²)^(3/2)), Qz/(4πε₀(a² + z²)^(3/2))); verify with pytest
- [x] 2.5 Review all five headers against the copyright rule in the spec (only setup, data and what is asked, in our own words; no book sentences, figures or solution steps) and against the "Reading an example" scenario; verify by reading each header next to the book's statement and recording the check here
  - Check: each header was read next to the book's statement of problems 4, 9/47, 19, 27/55 and 28. They give only the setup, the data and what is asked, in a different order and wording, and no solution steps or figures. In 019 and 027, a phrase that was close to the book's wording was rewritten. The answer formulas appear only in the rod's comment (019) and in the tests, as results to compare with, not as copied solution text. `zadatak_028.py` meets the "Reading an example" scenario.

## 3. Views and pictures

- [x] 3.1 Add `tests/viz/test_gallery_views.py` (marked `viz`): each example's `make_view(...)` computes with the layers from D5, and `main()` with `View.window` monkeypatched to do nothing prints one line per result, in the order of `results()`, before calling the window; verify with pytest, and that `tests/viz/cairo_baseline.json` is unchanged
- [x] 3.2 Fix field-line seeding for a body that a cross-section cuts into several dots (D9): in `src/fieldlab/viz/geometry/lines.py`, split the seeds between all charged dots by weight instead of seeding only the strongest; add tests to `tests/viz_geometry/test_lines.py`: a uniform ring cut by x = 0 gets lines starting on both sides (within one of each other) that follow the field, and a ring with Q' = Q0 cos φ starts no line at its negative dot; verify with pytest, and that `tests/viz/cairo_baseline.json` is unchanged
- [x] 3.3 Write `scripts/gallery_images.py` (D6), with a docstring saying when to run it, and run it to create `examples/slike/zadatak_004.png` … `zadatak_028.png`; verify that the five files exist, that the coverage guard from 1.1 passes, and by looking at each picture (each shows what its problem asks for, with nothing overlapping); tune the layers in D5 if a picture is unclear
  - Result: rendered at medium quality, 86–196 kB each. 004 and 019 are clear. 027 showed the one-sided field lines that led to task 3.2, and is symmetric after the fix. In 009 and 028 the vectors at the asked-for points are small: an arrow at a given point is at most 8% of the region, by fieldlab's design. Thicker arrows and another camera angle hardly helped, so the layers stay as in D5, and the arrow length is noted for the user as a possible later change.

## 4. Index, docs and version

- [x] 4.1 Write `examples/README.md` in Serbian Latin (D8): the five examples in course order, each with its picture, a one-line description, the features it shows and a link to its script, and a "how to get and run" section; verify that every link and picture path resolves (a small check in `tests/test_gallery.py`) and by reading it rendered as Markdown
- [x] 4.2 Point to the gallery from `README.md` ("Examples") and `docs/instalacija.md` ("Primeri"), and mark phase 3 in the `docs/idea.md` roadmap; verify that the links resolve and that every changed snippet still runs as written
- [x] 4.3 Raise the version to 0.6.0.dev0 in `pyproject.toml` with `uv lock`; verify that `uv run python -c "import fieldlab; print(fieldlab.__version__)"` prints `0.6.0.dev0`

## 5. Integration

- [x] 5.1 Run the full suite (`uv run pytest`, then `uv run pytest -m slow`), `uv run ruff check` (including `examples/` and `scripts/`), `openspec validate first-gallery --strict` and `tests/test_core_without_manim.py`; verify that all pass with only the documented skips, that `tests/viz/cairo_baseline.json` is unchanged and that nothing from `scratch/` is staged
- [x] 5.2 Upgrade fieldlab in the `elektrostatika` environment and ask the user to run two or three examples (from a terminal or VS Code's Run button) and read their headers; verify by the user's confirmation, and fix or record anything they report before archiving
  - Result: elektrostatika has 0.6.0.dev0. While trying the examples, the user found that `ipython` did not work in fieldlab: the venv had no IPython, so the shell fell back to pyenv's global one, which held a stale fieldlab 0.1.0.dev0. Fixed by adding `ipython` to the `dev` group (`uv add --dev ipython`; 834 tests still pass) and uninstalling the global copy. The user then asked to archive, commit and push.
