# Design

## Context

See proposal.md for why. In `src/fieldlab/viz/scene.py` there are three places that make heads:

- `_Builder._arrow` makes a Manim `Arrow` for field vectors and forces. Manim's
  `TipableVMobject.position_tip` (manim 0.22.1) turns the triangular tip about the z axis to the
  arrow's azimuth, then tilts it about the horizontal axis perpendicular to the arrow. So the tip
  always lies in the vertical plane that contains the arrow.
- `_Builder._triangle` makes field-line arrowheads and the heads of force components. It is a
  `Polygon` whose width direction is `d × z` (or `d × x` for a nearly vertical `d`). It is the same
  vertical plane.
- `_Builder.axes` makes each axis as a Manim `Arrow` directly.

A flat head in a vertical plane is seen edge-on whenever the camera looks along that plane. With
the default camera (φ = 70°, θ = −60°) that happens, for example, to O's arrow along +y in 028 and
to M's arrow in 009. Videos orbit the camera, and in the window the camera can be turned, so any
arrow is edge-on at some moment.

A prototype in a scratch script (not project code) added a copy of each head turned 90° about the
arrow, for 3D views only. In 009 and 028 the heads became clear arrowheads. In 004, field-line
heads that could not be seen before appeared. Nothing else changed visibly.

## Goals / Non-Goals

**Goals:**

- Every arrowhead in 3D readable from every camera angle, with no dependence on the camera.
- Today's head size, colour and opacity. Cross-sections unchanged.

**Non-Goals:**

- Shaded 3D cones (Manim's `Arrow3D`), lighting, or a new look for arrows.
- Changing arrow lengths or the shafts. A shaft is a stroke, which keeps its width from any angle.

## Decisions

### D1. A crossed head: today's triangle plus a copy turned 90° about the arrow

For a 3D view, each head gets a second triangle: a copy of the first, turned by 90° about the
arrow's direction through the head's tip (for `Arrow`) or its centre (for `_triangle`). The two
share the tip and the axis, and their width directions `w₁` and `w₂` are perpendicular to each
other and to the arrow.

Why it works: seen along a unit direction `v`, a head's width shrinks to `√(1 − (w·v)²)` of its
face-on width. Since `(w₁·v)² + (w₂·v)² ≤ 1`, one of them is at most 1/2, so the wider of the two
projections is at least `√(1/2) ≈ 0.707`. The union of two filled, same-coloured triangles with a
common tip and axis looks like one triangle that wide. This holds for every `v`, so the rule needs
no camera, which is what videos and the window need.

Alternatives considered:

- *Turn the head to face the starting camera.* This is the best look in the pictures, but it is
  edge-on again during a video's orbit or after turning the camera in the window, unless every head
  gets an updater. Under OpenGL that would mean work on every frame.
- *Manim's `Arrow3D` (cone and cylinder).* Readable from every angle and shaded, but it is a surface
  of many faces. Under Cairo, a 3D grid of 216 arrows would render far more slowly, the look
  (shading, a thick shaft) would differ from every other line in the picture, and `width=` would
  need a new meaning.
- *Three or more copies.* The guaranteed width rises only from 71% to 87%, the outline becomes a
  star from some angles, and the number of polygons grows. Two copies are enough.

### D2. One helper, used by every head in 3D

`_Builder._crossed(mob, head, direction, about)` adds `head.copy().rotate(PI / 2, axis=direction,
about_point=about)` to `mob` and returns `mob`. It does nothing when `not self.three_d`. It is used
in three places:

- `_arrow`: `head = arrow.get_tip()`, `direction = end − start`, `about = end`. The copy becomes a
  submobject of the `Arrow`, so opacity changes (`set_opacity`) and z-index apply to it too.
- `_triangle`: it returns a `VGroup(tri, copy)` in 3D. The callers only add the result to a group,
  so a `VGroup` fits.
- `axes`: the same as `_arrow`, for each axis's `Arrow`.

The copy is made after Manim has placed and sized the tip, so tip length, the `width=` factor and
the `tip_length` cap from `longer-point-arrows` carry over unchanged.

### D3. Tests

- A geometric test (`tests/viz/test_look.py`, marked `viz`) builds a 3D view with field vectors at
  points, forces with components, field lines and axes. For each head it finds the two triangles,
  checks that they share their tip and axis and that their width directions are perpendicular, and
  projects them along 200 directions spread over the sphere (a Fibonacci lattice): the width across
  the arrow is at least 0.70 of the face-on width every time. It does the same for 009's M with the
  starting camera.
- A cross-section view's heads are single triangles, and the `dipole_section` baseline is
  unchanged.
- `tests/viz/test_opengl_scene.py`: a 3D view with field vectors builds under OpenGL, and each
  arrow has its crossed head.
- `problem_4_3d` in `tests/viz/cairo_baseline.json` is recorded again with
  `FIELDLAB_UPDATE_BASELINE=1`, after the pictures have been looked at.

## Risks / Trade-offs

- [Where the two triangles overlap, a half-transparent head is drawn twice and looks denser: field
  lines are at opacity 0.7, so the overlap reaches about 0.91.] → Field-line heads are small, and the
  overlap is a thin wedge along the axis. The 004 picture is checked for it. If it shows, it is
  recorded and the user is asked. Lowering both copies' opacity would make the parts outside the
  overlap fainter, so it is not a fix. Drawing the heads of half-transparent layers solid is one
  option, but it changes the look that `sizes-and-opacity` set.
- [More polygons: one per head.] → A 3D grid adds 216 triangles, which is small next to the field
  lines' points. The render times of the gallery pictures are compared before and after.
- [Cairo's depth sort orders the two triangles of a head separately.] → They have the same colour,
  so their order is invisible. Names and point charges keep their z-index above all layers.
- [The 3D baseline changes.] → Expected and recorded once, as in `sizes-and-opacity`. The
  cross-section baseline must stay the same.
