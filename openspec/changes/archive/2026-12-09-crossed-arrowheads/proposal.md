# Proposal

## Why

In a 3D view every arrowhead is a flat triangle. Manim stands an arrow's head upright in the
vertical plane through the arrow, and fieldlab's own heads on field lines and force components do
the same. When the camera looks along that plane, the head is seen edge-on and shows as a thin
spike or nothing at all. In the gallery, the heads at M in 009 and at O in 028 read as spikes, so
the direction of the field is hard to see exactly where the problem asks for it. Several
field-line heads in 004 cannot be seen at all. The longer arrows from `longer-point-arrows` made
this more noticeable.

## What Changes

- In a 3D view, every arrowhead is drawn as two copies of today's triangle that cross at a right
  angle along the arrow. From any camera angle, at least one is seen broadly, so the head shows at
  least about 70% of its face-on width, unless the arrow points almost straight at the camera.
- This covers field vectors (grid and given points), forces and their components, field-line
  arrowheads and the axes' arrowheads. The size and colour of the heads do not change.
- It holds for every camera angle, so it also works while a video orbits the camera and when the
  camera is turned in the window.
- Cross-sections are drawn flat and do not change.
- The Cairo baseline for the 3D case (`problem_4_3d`) is recorded again, and the cross-section case
  stays the same. The pictures of the 3D examples, 004, 009 and 028, are made again.

No API changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `visual-layers`: a new requirement, "Arrowheads in 3D", says that every arrowhead in a 3D view
  stays readable from any camera angle.

## Impact

- `src/fieldlab/viz/scene.py`: one helper adds the crossed copy of a head, used by `_arrow`,
  `_triangle` and the axes when the view is 3D.
- Tests: a geometric test of the crossed heads in `tests/viz/test_look.py`, a check under OpenGL
  in `tests/viz/test_opengl_scene.py`, and the re-recorded `tests/viz/cairo_baseline.json` entry
  for `problem_4_3d`.
- `examples/slike/zadatak_004.png`, `zadatak_009.png` and `zadatak_028.png`.
- No new dependencies.
