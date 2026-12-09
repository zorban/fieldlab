# Tasks

## 1. Crossed heads

- [x] 1.1 Add `_Builder._crossed(mob, head, direction, about)` to `src/fieldlab/viz/scene.py` and use it in `_arrow`, `_triangle` (returning a `VGroup` in 3D) and `axes`, only when the view is 3D (D1, D2). Verify with a new `viz` test in `tests/viz/test_look.py`: a 3D view of problem 4 with `field_vectors(at=[...])`, `forces(components=True)`, field lines and axes has two triangles in every head; they share their tip and axis, their width directions are perpendicular, and projected along 200 Fibonacci-lattice directions each head is at least 0.70 as wide as face-on (and a single triangle fails this check, so the test has meaning). 009's arrowhead at M with the starting camera is at least 0.70 as wide as face-on. In a cross-section every head is a single triangle
- [x] 1.2 Extend `tests/viz/test_opengl_scene.py`: a 3D view with field vectors and forces builds under OpenGL and each arrow has its crossed head; verify with pytest

## 2. Baseline and pictures

- [x] 2.1 Render the gallery's 3D pictures (004, 009, 028) with `scripts/gallery_images.py`, noting the render times before and after; verify by looking at each picture (heads readable, no visibly denser overlap on half-transparent field-line heads; if there is, record it and ask the user, design Risks) and that 019 and 027 are unchanged (`git status` shows no change to them)
- [x] 2.2 Record the `problem_4_3d` baseline again with `FIELDLAB_UPDATE_BASELINE=1` after looking at its picture; verify that `tests/viz/test_cairo_unchanged.py` passes twice in a row and that the `dipole_section` hash is unchanged (`git diff tests/viz/cairo_baseline.json` shows only `problem_4_3d`)

## 3. Integration

- [x] 3.1 Run `uv run pytest`, `uv run pytest -m slow`, `uv run ruff check` and `openspec validate crossed-arrowheads --strict`; verify that all pass
- [x] 3.2 Ask the user to run `examples/zadatak_009.py` and `zadatak_028.py` from fieldlab (`uv run python examples/...`), turn the camera in the window and look at the arrowheads; verify by the user's confirmation, and fix or record anything they report before archiving
