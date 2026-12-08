# Design

## Context

See proposal.md for why. The current state, in `src/fieldlab/viz/geometry/vectors.py`:

- `field_vectors(..., at=P)` sets `cell = style.EXPLICIT_CELL * region.size` (0.10) and calls
  `log_scale(mag, 0.25 * cell, 0.8 * cell)`. That is the grid's rule: lengths between 2.5% and 8% of
  the region, spread linearly in `log|E|` between the layer's 5th and 95th percentiles. The same
  normalised value `t` picks the colour (`style.magnitude_color(t)`, where 1 is the strong end of
  the ramp).
- With one point, `t = 0.5`, so the arrow is 5.25% of the region. With two points, one always
  gets `t = 0` and the other `t = 1`, whatever their ratio.
- `Scene.layer` draws each arrow with `tip = 0.35 * length * w` (scene units). `_arrow` caps the tip
  at half the arrow and at no less than Manim's 0.35.
- A point's label is placed at `position + (0.04, 0.04, 0) * region.size` (`Scene.layer`, the
  `"point"` branch). It does not know about any other layer.

Measured on the gallery (region's largest side, `|E|`):

| Example | Region | Arrows now | `|E|` |
|---|---|---|---|
| 009 | 0.18 m | M: 5.3% | 778 V/m |
| 019 | 0.36 m | P: 5.3% | 719 V/m |
| 028 | 0.36 m | O: 8.0%, M: 2.5% | 572, 377 V/m (ratio 1.52) |

The grid's rule is kept exactly as it is, because the Cairo baseline (`tests/viz/cairo_baseline.json`)
draws a grid of vectors.

## Goals / Non-Goals

**Goals:**

- An `at=` arrow is long enough to read as the answer to the problem.
- In an `at=` layer, arrow lengths and colours show the real ratios of `|E|`.
- A point's label stays readable when an arrow starts at that point.

**Non-Goals:**

- A `length=` option on `field_vectors`. The new default should be right for the gallery, and an
  option can follow if students need one.
- Any change to grid arrows, to forces or to the window.
- Changing the example scripts. Only their pictures are made again.

## Decisions

### D1. The length and colour rule for arrows at given points

For an `at=` layer with strengths `|E|ᵢ`, let `E_max` be the largest. Then:

```
r_i  = log10(E_max / |E|_i)          # 0 for the strongest arrow
t_i  = 1 - clip(r_i / DECADES, 0, 1)  # 1 = strongest, 0 = ten or more times weaker
L_i  = L_max * (MIN_RATIO + (1 - MIN_RATIO) * t_i)
```

with `L_max = 0.15 * region.size`, `MIN_RATIO = 0.25` and `DECADES = 1`. The colour uses the same
`t_i`. A single arrow gets `t = 1`: the full length, and the strong end of the colour ramp (the
yellow that O has in 028 today).

The rule is still linear in `log|E|` within the range, so the "Log-scaled length" scenario holds.

Resulting lengths: 009 M: 15%. 019 P: 15%. 028 O: 15%, M: 13.0% (`r = 0.18`, `t = 0.82`).

Alternatives considered:

- *Only raise `EXPLICIT_CELL`.* This makes the arrows longer, but 028 would still show a 3.2× length
  ratio for a 1.5× field ratio. The percentile spread suits a grid of dozens of arrows, not two.
- *Lengths proportional to `|E|`, as for forces.* Points at different distances from a charge
  differ by large factors, so the weaker arrows would shrink to dots: the problem this change
  fixes.
- *A `length=` option and calling it in the examples.* This adds a knob to every gallery script
  and leaves the default too short for students' own views.

Why 15%: the largest force arrow is 25%. An `at=` arrow shares its corner of the picture with the
point's label and often with an axis label, and 15% is about three times the old single arrow.
Why one decade: two points at `r` and `2r` from a point charge (ratio 4) get 55% and 100%, a clear
difference. A ratio of 1.5 gives 86%, which reads as "about the same", and that is true.

### D2. Arrowheads stay their old size

The tip is `0.35 * length * w`. For an `at=` arrow, `length` is capped at `0.08 * region.size` in
that formula, which is the longest `at=` arrow before this change. `VectorsLayer` gains
`tip_length: float | None`, in metres: `None` for a grid layer (unchanged) and `0.08 * region.size`
for an `at=` layer. The scene uses `min(length, tip_length)` when computing the tip. Keeping the
cap in the layer, not as a test in the scene, keeps the scene free of the grid-or-points
distinction.

Alternative: scale the head with the arrow. A 15% arrow with a head 35% of its length looks like a
large triangle, and it covers the point's label and nearby field lines.

### D3. A point's label moves away from an arrow at the point

In the `"point"` branch of `Scene.layer`, the scene looks for arrows in the view's other vectors
layers (`self.c.layers`) whose tail is at the point's position, within `1e-9 * region.size`. If
there are none, the label goes where it goes today, so views without such an arrow are unchanged.

If there are any, it tries candidate offsets of the same size around the dot, in this order:
today's `(+0.04, +0.04)`, then `(−0.04, +0.04)`, `(+0.04, −0.04)` and `(−0.04, −0.04)`. The
offsets lie along the region's two in-plane axes in a cross-section and along x and y in 3D. Each
candidate's centre and the arrow's tail and tip are projected with `Scene._project`, which is
already used to fit the plot. The scene takes the first candidate whose label box (the label's
size around its projected centre, plus a small pad) does not touch the projected arrow segment. If
every candidate touches it, the scene takes the one whose centre is farthest from the segment.

This works in 3D too, because the decision is made on screen, where the overlap is seen. Choosing
on screen with the starting camera means that turning the camera in the window can still bring the
two together. That is accepted: the label is right in the picture students see first and in the
gallery images.

Alternative: always place the label opposite `E`, in world space. In 3D, an `E` nearly along the
view direction would put the label on top of the dot.

### D4. Constants

In `style.py`, `EXPLICIT_CELL` is replaced by `POINT_ARROW_LENGTH = 0.15`,
`POINT_ARROW_MIN_RATIO = 0.25`, `POINT_ARROW_DECADES = 1.0` and `POINT_ARROW_TIP_LENGTH = 0.08`, all
fractions of the region's largest side (apart from the ratio and the decades), under the existing
"sizes" heading. `log_scale` stays as it is for the grid. A new function, `ratio_scale(mag, l_max)`,
holds D1.

### D5. Tests and pictures

- `tests/viz_geometry/test_vectors.py`: a single point gives 15% and `t = 1`; 028's two points give
  15% and 85–88%; a ratio of 100 gives a quarter; three points at 1000, 100 and 10 V/m in a layer
  with a stronger fourth point grow in equal steps where unclipped; `tip_length` is `None` for a
  grid and 8% for `at=`; the grid's lengths for a fixed system are unchanged.
- A `viz` scene test: build the 009 view and a cross-section with `point(M)` and
  `field_vectors(at=[M])`, and check that the label's screen box does not touch the projected
  arrow. A view without an arrow at the point keeps today's label position.
- `tests/viz/cairo_baseline.json` is unchanged, which shows that grid arrows and views without
  `at=` are unchanged.
- `scripts/gallery_images.py` makes 009, 019 and 028 again, and each is looked at. 004 and 027 have
  no `at=` arrows, so they stay as they are.

### D6. An axis reaches past the arrows at given points

Added after the 019 picture (see Risks). In `View.compute`, after the layers, each drawn axis `i`
is checked against the tips (`start + direction * length`) of the arrows in `at=` layers (those with
`tip_length` set). If a tip's coordinate `i` is closer than `AXIS_ARROW_GAP = 0.05 * region.size` to
the axis's end `hi`, or beyond it, `hi` becomes `tip_i + AXIS_ARROW_GAP`. Only the `hi` end carries
the axis's arrowhead and label, so only that end moves. The ticks stay those of the region, and the
region does not change, so field lines, equipotentials and grids are computed as before.

The rule uses the coordinate alone, not the distance from the axis line. An arrow far from the axis
can therefore lengthen it too. That only makes an axis longer, never covers anything, and is simple
to state.

Alternatives considered:

- *A shorter arrow.* Tried at 12%: the tip still touched the label, and the arrow still covered the
  axis's own arrowhead.
- *Growing the region to hold the arrows.* The arrows' lengths depend on the region's size, so this
  would be circular, and it would change every layer's sampling.
- *Moving only the axis label.* The axis's arrowhead would still be under the arrow, and the label
  would no longer be at the end of its axis.

## Risks / Trade-offs

- [A 15% arrow can reach past the region or into an axis label: P in 019 sits at x = 15 cm on the
  x axis and points along +x, so its tip reaches x ≈ 20 cm.] → Found while making the pictures: at
  15% the arrowhead covered the "x" of `x [cm]`, and at 12% it still touched it, so a shorter length
  does not help. D6 makes the axis longer instead. In a cross-section the plot fitting boxes the
  layers and axes, so the plot shrinks rather than leaving the frame. In 3D it boxes only the axes
  and bodies, so 009 and 028 are checked by eye for an arrow that leaves the frame.
- [Every user view with `at=` looks different.] → Only lengths, colours and point labels change,
  in the direction the gallery needs. The change is noted in the proposal, and no API changes.
- [The colour of a single arrow moves from the middle of the ramp to the strong end.] → A single
  arrow has nothing to compare with, so its colour carried no information. The strong end is the
  more visible one on black.
- [The label rule uses the starting camera.] → See D3. A turned camera in the window can bring the
  label and arrow together again, and the gallery images use the starting camera.
