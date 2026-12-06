# Proposal

## Why

Phases 0–1 gave FieldLab a tested physics core, but a student can only print numbers. The main
idea of the project (idea §1–2) is that students fail on the *mental picture*. So the next step,
roadmap phase 2, is to draw a system: its charges, field vectors, field lines, equipotentials and
forces, as a quick preview and as a rendered video. The first gallery (phase 3, the first version
students can try) needs this drawing layer before it can show anything.

## What Changes

- **`System.view()`** returns a `View` of the system: a 3D scene, or a 2D cross-section with
  `System.view(cross_section="z=0")` for problems that are effectively 2D (infinite lines, strips).
  The view chooses a region that covers the system and accepts an explicit `region=`. Manim is
  imported only here; calculations still never import it.
- **Bodies drawn automatically**: every source in the system is drawn in its true position and
  shape. Positive charge is red and negative charge is blue. Point charges are spheres sized by
  `|Q|`, a non-uniform density is shown as a varying colour on the body, and infinite bodies are cut
  to the region with ends that fade out. Each body is labelled with its name (`Q₁`, `Q₂`, …).
- **One call per visual layer**, with sensible defaults:
  - `view.field_vectors()`: arrows on a grid or at chosen points, log-scaled lengths, coloured by `|E|`;
  - `view.field_lines()`: lines traced from the charges, with the number of lines proportional to the
    charge, ending on negative charges or at the edge of the region;
  - `view.equipotentials()`: equipotential lines in a plane, with automatic or given levels;
  - `view.forces(on=..., components=...)`: force arrows from `System.force_on`, with an optional
    component breakdown;
  - `view.point(at, name)`: a marked point such as `A(a, 0, 0)`;
  - `view.title(...)`, a legend of the layers, axes with tick values in a suitable unit
    (mm, cm or m), and a camera angle.
- **Serbian Cyrillic on screen by default**: the legend, the titles and the default labels
  ("Линије електричног поља", "Сила на Q₃", "Пресек z = 0") are in Serbian Cyrillic.
  `System.view(alphabet="latin")`, or the package-wide setting `fieldlab.settings.alphabet`, switches
  them to Serbian Latin. Symbols stay in Latin and Greek letters in both alphabets, as in the book:
  charge and point names, `E`, `V`, `F`, `ρ_s`, formulas, the axis letters x, y, z and units. The text
  is typeset with system fonts and the symbols with LaTeX, so Cyrillic needs no extra LaTeX packages.
- **Preview and render**: `view.show()` renders a quick low-quality still image. It is displayed
  inline in Jupyter and opened in the system viewer from a script. `view.render("zadatak_004.mp4")`
  writes a video in which the layers appear one after another, followed in 3D by a camera orbit. A
  `.png` or `.gif` path is also accepted, and the quality is selectable.
- **Escape hatch to Manim**: `view.scene_class()` returns the Manim scene, so advanced users can
  subclass it and add their own animations.
- **Fast field sampling for drawing**: a manim-free sampling layer evaluates `E` and `V` on grids
  and along field lines. Sources whose exact numeric path is slow (off-axis discs, arcs, non-uniform
  densities: measured at 0.6–2.4 ms per point, and up to 180 ms in a degenerate case) are approximated far from the body by a vectorised
  sum over charge elements, within a visual tolerance of 1e-3. This layer works with any vector or
  scalar field, as idea §6 asks, not only with `E` and `V`.

Out of scope (later phases): `view.explain(...)` animations; result panels with formulas; plots such
as `E(r)` beside the scene; 3D equipotential surfaces, colour maps and the potential "terrain";
conductors and dielectrics; the examples gallery (phase 3); a light theme for printing.

## Capabilities

### New Capabilities
- `system-view`: creating a view from a system (3D or cross-section), the region and the
  coordinate-to-screen mapping, axes, camera, titles and legend in Serbian Cyrillic (or Latin), preview (`show`) and
  render to video or image, Jupyter display, access to the Manim scene, and the error when manim is
  missing.
- `visual-layers`: what each layer draws and how: bodies (shape, colour by charge sign and density,
  labels), field vectors, field lines (seeding, direction, termination), equipotentials (plane,
  levels), forces (scale, components) and marked points, including the in-plane rules for
  cross-sections and the visual accuracy of the sampled fields.

### Modified Capabilities
<!-- None: System's calculation requirements, the source contract and the setup requirements are
     unchanged. `System.view()` is specified in `system-view`, and "calculations do not import
     manim" (project-setup) still holds as written. -->

## Impact

- New code: `src/fieldlab/viz/` (`view.py`, `layers/`, `sampling.py`, `shapes.py`, `scene.py`,
  `style.py`), `System.view()` in `physics/electrostatics/system.py` (which imports `fieldlab.viz`
  lazily, inside the method), and an internal per-source flag that says whether its numeric path is
  vectorised.
- Tests: manim-free tests of the sampled geometry (arrow directions, field-line tangency and
  termination, contour levels, force arrows), plus rendering smoke tests marked `viz`.
- Dependencies: `contourpy` (small, with wheels for every platform) is added to the `viz` extra for
  contour extraction. IPython is used only when it is already present, to detect Jupyter.
- Settings: `fieldlab.settings.alphabet` (`"cyrillic"` by default, or `"latin"`).
- Docs: README and `docs/instalacija.md` get a short "first picture" example. The on-screen language
  decision in `docs/idea.md` (§4, §11: "Serbian Latin on screen") is updated to "Serbian Cyrillic by
  default, Latin optional; symbols in Latin". The physics layer and
  its public API do not change.
