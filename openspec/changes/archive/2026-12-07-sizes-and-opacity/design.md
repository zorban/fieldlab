# Design

## Context

What exists (phase 2b, archived as `2026-12-06-interactive-window`):

**Text sizes.**
- Four constants in `viz/scene.py` set them: `TITLE_SIZE = 30`, `LEGEND_SIZE = 20`,
  `LABEL_SIZE = 26` and `TICK_SIZE = 16`.
- Others are derived from them: axis labels `TICK_SIZE + 4`, equipotential values
  `TICK_SIZE + 2`, and legend formulas 1.15 × the text.
- `_label()` uses `LABEL_SIZE` as a default argument value, which is evaluated when the
  function is defined. Body names, point names, force labels and "F = 0" all use that default.

**Layout constants that depend on the sizes.**
- The legend's wrap width, `LEGEND_MAX_WIDTH = 4.6` scene units.
- `TICK_CLEARANCE_3D = 0.5`.
- In 2D, `_fit` and the tick-overlap filter use the real bounding boxes.
- Equipotential value positions are chosen in `geometry/contours.py` (`_place_labels`), away from
  bodies and from each other in metres. The scene does not check whether the drawn text then
  overlaps.

**Stroke widths** are literals in `_Builder.layer`:

| Layer | Width |
|---|---|
| vectors | 3 |
| field lines | 2.5 |
| equipotentials | 2 |
| forces | 8 |
| force components | 4 |

Line arrowheads are flat triangles, and legend swatches are 6 wide.

**Charges.** A point charge is a sphere of radius `POINT_CHARGE_RADIUS = 0.03` × the region's
largest side, times `(|Q|/Q_max)^(1/3)` but at least 0.4 of that. `geometry/lines.py` starts field
lines at the same radius.

**Draw order.**
- Under Cairo, `ThreeDCamera.get_mobjects_to_display` sorts only 3D-shaded mobjects (the spheres)
  by depth. Everything else is drawn in scene order, after the shaded ones.
- `build()` adds the bodies and their names first and each layer afterwards, so equipotential
  and field lines are drawn over the names (seen in the 2026-12-07 comparison).
- Under OpenGL, mobjects are drawn in scene order. Labels have depth testing off.

**Opacity.**
- Only projections are faded (`PROJECTION_OPACITY = 0.35`).
- The helpers `_polyline`, `_triangle`, `_arrow` and `_label` take an `opacity`.
- Under Cairo, labels have a dark outline at full opacity.

**Settings and specs.**
- `View` resolves `alphabet` once, when it is created.
- Layer methods check their arguments and store frozen specs.
- `compute()` makes manim-free geometry layers.

**Tests.** `tests/viz/test_cairo_unchanged.py` compares the SHA-256 of two Cairo previews (book
problem 4 in 3D, and the dipole cross-section) with `tests/viz/cairo_baseline.json`.

**The comparison.** On 2026-12-07 three looks were rendered with temporary patches from the
scratchpad, for the user's three charges (±1 µC, 10 mm apart) in 3D and in `z = 0`. The user chose
look B. See proposal.md for the motivation.

## Goals / Non-Goals

**Goals:**

- Look B as the default, with a visual hierarchy: names and forces first, the field second, and
  values and ticks last.
- One text factor per view, and one width factor and one opacity per layer. All are resolved and
  checked at the call.
- After the new look is in, defaults stay byte-identical. The baseline is recorded once, from B,
  and then guards everything after it.
- Geometry modules stay unaware of looks. The one exception is the charge radius constant, which
  they already read.

**Non-Goals:**

- Changing a layer that has already been added. There is no layer-editing API.
- Sizes for single names, for example `view.label(q3, size=...)`. It was discussed, and the
  hierarchy in the default look makes it less needed. It can be added later as its own change.
- Colours, fonts, the title and legend sizes, the size or opacity of bodies, the point marker
  size, and the length of field vectors.

## Decisions

### D1. The default look (B) as named constants

**In `style.py`** (manim-free):

```python
NAME_SIZE = 30          # source and point names, force labels
TITLE_SIZE = 30
LEGEND_SIZE = 13
AXIS_LABEL_SIZE = 18
TICK_SIZE = 14
VALUE_SIZE = 13         # potentials on equipotentials
WIDTHS = {"vectors": 3, "lines": 2, "equipotentials": 1.2, "forces": 8, "components": 4}
POINT_CHARGE_RADIUS = 0.015
```

- The size constants move out of `scene.py`, so that each kind of text has its own name. Their
  old derivations (`+4`, `+2`) are dropped.
- `_label()` takes `size=None` and resolves it at call time, so a default argument fixed when the
  function was defined can no longer hide a change.

**Field lines start on the smaller spheres** (found while implementing). Seeds were placed at
`radius + 1.5·d_min` from a point charge. With spheres half as large, that left a dark ring as wide
as the sphere between the dot and its lines. A point charge's body is the point itself, so the
accuracy rule (nothing drawn closer than `d_min` to a body) allows starting at
`max(radius, 1.05·d_min)`:
- Charges at full size (radius 1.5 % > 1.05 %) get lines exactly from the surface.
- The smallest (0.6 %) keep a gap of 0.45 % of the region.

In 3D a point charge was drawn as a sphere only above `0.006 ×` the region's side, otherwise as a
flat dot in the xy plane. With the old radius every charge passed. With the new one the smallest
(at the 0.4 floor, exactly 0.006) became a thin sliver seen from an angle, so in 3D every point
charge outside a projection is now a sphere.

Balls, discs and other bodies with a real surface keep `radius + 1.5·d_min`. A straight stub from
the surface to the seed was tried first and rejected: it breaks the accuracy rule and shifts the
arrowheads.

**After the review of the images** (user, 2026-12-07):
- The legend is smaller (13 instead of 20, wrap width 3.0 instead of 4.6, so it wraps as
  before) and sits in the bottom right corner instead of the top left, where it competed with the
  title. The 3D views have the most free space there.
- In a cross-section `_fit` first places the plot as if there were no legend. Only if its box then
  overlaps the legend's (with the margin) is it fitted again with the legend's left edge as its
  right border. Most plots are limited by the height, so they stay centred.
- 16 was tried first. Seen at `"small"` (0.8 × 16 ≈ 13) in the text-size review, the user chose
  that as the default.

**Force colour** (user, 2026-12-07, from a side-by-side comparison): magenta `#E040FB` instead
of orange `#FF9800`. Orange blended into the yellow field lines, most of all in 3D around the
charge the force acts on. Pink `#FF4081` merged with the red of positive charges where an arrow
starts. Magenta is apart from the yellow lines, cyan equipotentials, red and blue charges and the
violet-to-yellow vector colours.

**Default opacity of the field** (user, 2026-12-07, after the width and opacity review): at
full opacity the yellow field lines and cyan equipotentials looked too bright and competed with
the forces. Three versions were compared side by side: today's, normal width at 0.7, and thin at
0.7. Thin at 0.7 made equipotentials and their values too faint, most of all in a cross-section
and on a projector. The user chose normal width at 0.7:
- `style.FIELD_OPACITY = 0.7` is the default `opacity` of `field_lines` and `equipotentials` (in
  their signatures, so `help()` shows it). The other layers stay solid.
- `opacity=1` still means solid, so the bright look stays one argument away.
- Forces stay `"normal"` and solid.
- The baseline was recorded again for this (task 4.6).

**Why B's numbers.**
- Names at 30 and values at 13 give a ratio of 2.3. Q and F read first, and the values stay
  legible at medium quality (13 pt is the smallest size that kept "1,75 MV" readable in the
  comparison; C's 12 was at the edge).
- Equipotential lines at 1.2 against field lines at 2 keep the field direction dominant. C's
  1.0 nearly vanished at low quality.
- A radius of 1.5 % keeps the charges findable with their colour visible. C's 0.9 % made them
  disappear under the lines.

**Rejected: look C**, and keeping today's look A with controls only. The user compared them side
by side and chose B.

### D2. Names on top

**Names on top.** Source names, point names and force labels (`scene.fieldlab_parts`
`"body_labels"`, plus the layers' name and force labels) are drawn after everything else:

- **Cairo:** they get `z_index = 10`. `Camera.get_mobjects_to_display` sorts by `z_index` first
  (`use_z_index=True`), and the 3D depth sort is stable and only moves shaded mobjects, so the
  names stay last. This also holds for a user's subclass that adds mobjects later.
- **OpenGL:** draw order is scene order. `build()` moves the names to the end of `scene.mobjects`
  after every layer it adds (`scene.bring_to_front`). Depth testing is already off for them.
- **During the build-up animation:** a layer's names fade in with the layer, and each later play
  keeps the names in front because of their `z_index`.

Tick values and axis labels are not raised. They may stay under lines, as now, because they are
the least important text.

**Point charges above the layers** (from the review of a weak charge next to a strong one,
where the force arrow, which starts at the charge's centre, covered half of the small dot):
- Bodies made only of dots (point charges, and an infinite line or a projection seen in a
  cross-section) are drawn above every layer and under the names. Larger bodies (balls, discs,
  rings, sheets) stay under the layers, so lines in front of them are not hidden.
- **Cairo:** they get `z_index = 5`. In 3D, `ThreeDCamera` sorts the shaded faces of every sphere
  before all flat mobjects, whatever their `z_index`, so 3D views use a small subclass,
  `_LayeredThreeDCamera`, that sorts its result again by `z_index` (stable). Within each level
  the depth order of the faces is kept, so the spheres keep their shading.
- **OpenGL:** the bodies are added to the scene as separate mobjects (`fieldlab_parts["bodies"]`
  stays the group of them), and the point bodies are moved to the front with the names after
  each layer. Moving a submobject of a group that is in the scene would draw it twice.
- Field lines already start on the sphere's surface, so nothing of a line is lost.

**Rejected:** starting force arrows at the edge of the dot. It needs the drawn radius in the
force layer and leaves the arrow detached from the charge it acts on.

**Rejected:** adding the names last in `build()` only. That breaks the build-up animation, where
names appear with their layer, and it breaks subclasses that add mobjects afterwards.

### D3. Overlapping potential values left out

The geometry keeps choosing one position per line (unchanged). The scene then filters, in the same
way as tick values:

- **Cross-sections:** a value is dropped if its bounding box overlaps a name, a force label or a
  value already kept, using the existing `_overlaps`. Values are checked smallest |V| first. Those
  are the outer lines, away from the crowded rings, around positive and negative charges alike.
  The geometry's own order is ascending V, which is outer-first only around positive charges, so
  the geometry now also records each label's level (`ContoursLayer.label_levels`).
- **3D:** overlaps depend on the camera, so a value is dropped when its centre is closer than its
  own width to a kept value's centre or to a name's centre, in scene units.
- `scene.fieldlab_parts["values"]` records the kept values for tests.

**Rejected:** moving values instead of dropping them. Near a charge, every nearby place is taken
by the neighbouring rings, so a moved value would land on another line's value.

### D4. Words, factors and checks

The controls from the first version of this plan are unchanged, now measured from the default
look:

```python
TEXT_SIZES = {"small": 0.8, "medium": 1.0, "large": 1.25}
TEXT_SIZE_RANGE = (0.5, 3.0)
LINE_WIDTHS = {"thin": 0.6, "normal": 1.0, "thick": 1.6}
LINE_WIDTH_RANGE = (0.25, 4.0)
```

**Functions:** `text_scale()`, `width_scale()` and `check_opacity()` either return a float or raise
`InvalidInputError`:
- A `bool` is rejected first.
- Then a word is looked up.
- Then a real, finite number is checked against its range (opacity: `0 < o ≤ 1`).
- The message lists the words and the range.

`resolve_text_size()` falls back to `fieldlab.settings.text_size`.

**Why these steps:** 1.25 for text is the common typographic step (about 1.2 per CSS keyword or
matplotlib size name). One step of 1.6 each way for widths is clearly visible. The ranges stop
values that only produce broken layouts.

**Alternatives rejected:**
- more words, because a number covers them
- point sizes, which would expose internals and lose the proportions
- `alpha`, because Manim and CSS say opacity
- a `style={...}` dict, which is harder to discover and to check

### D5. Carrying the values to the scene

- **The view:**
  - `View.__init__(..., text_size=None)` resolves and stores the factor.
  - The `text_size` property returns it, and its setter checks the value with `text_scale()`.
    The setting is not consulted there, so `view.text_size = "large"` followed by `refresh()`
    works in the window.
- **Layer specs** gain `width: float = 1.0` and `opacity: float = 1.0`. `PointSpec` gets only
  `opacity`. Both are checked before the spec is appended.
- **`ComputedView`** gains:
  - `text_scale`
  - `layer_styles: list[LayerStyle]`, one per layer, where `LayerStyle(width=1.0, opacity=1.0)`
    is a frozen dataclass in `view.py`
  - `LegendEntry.style`

**Rejected:**
- style fields on the geometry layers, which would mix looks into manim-free code
- `(layer, style)` pairs in `layers`, which would change every consumer for no gain

### D6. Applying the factors in the scene

**Text.**
- Every size from D1 is multiplied by `k = text_scale`. The legend's formula factor of 1.15
  applies on top of that.
- The legend scales as a block: swatch length, gaps and row spacing grow by `k`.
- The wrap width is `min(3.0 × k, 0.4 × frame width)`.
- `TICK_CLEARANCE_3D` grows by `k`.
- The D3 filter uses the scaled boxes and widths.
- **Names that grow move outward.** For `k > 1`, a body's name moves outward from the body's centre
  by `(k − 1) ×` half its default-size diagonal. Point and force labels move the same way. For
  `k ≤ 1` nothing moves.
- **The title and legend stay inside the frame.** A title wider than the frame, or a legend taller
  than the space below the title, is scaled down to fit (only at large factors).

**The plot around the title and legend** (found in the text-size review: at `2` the legend
covered a 3D view's charges, and a cross-section scaled to clear it shrank its text to 1.68×):
- `_fit` scales the plot's geometry (axes, bodies, layers) about the origin and shifts it. Labels
  keep their size: their centres follow, and names, force labels and point names keep their offset
  from the body or arrow they belong to. This repeats until the box fits, because labels do not
  shrink.
- **Cross-section:** the box is the whole plot, as before.
- **3D:** the box is the axes, the bodies and all labels on screen. Field lines and vectors may
  pass under the legend. Nothing changes unless that box overlaps the title or the legend, so the
  medium pictures stay as they were. The screen box uses Cairo's own projection at the starting
  camera (`_project`, equal to `ThreeDCamera.project_points`), and a screen shift becomes a move
  in the scene through the camera's rotation. The camera is not zoomed: OpenGL would scale the
  names with it, and the window's `r` key restores the camera, not the plot.
- During a video's orbit the plot turns about the origin, so a moved plot swings off centre a
  little. That only happens at large factors.
- **Rejected:** capping the legend's size in 3D (breaks "every text scales together"), and
  accepting the overlap.

**Lines (layer style `(w, o)`).**
- Stroke widths are `w ×` the values in D1.
- Arrowheads:
  - triangles on lines and on force components are `w ×` their size
  - arrow tips of vectors and forces are `w ×` their length, still capped at 0.5 of the arrow
    length
- Opacity goes through the helpers' parameters, multiplied by any projection fade. It is never
  applied with `VMobject.set_opacity` on an open polyline, which would set its fill and draw it
  as a filled shape:
  - polylines and dashed lines use `stroke_opacity`
  - triangles use `fill_opacity`
  - arrows use `set_opacity`, as today
- The layer's labels use `o`, times the projection fade for a point outside the plane. Under
  Cairo their dark outline takes the label's opacity, as it already did for the projection fade
  (found while building: the outline was never opaque for faded labels, so this keeps the
  default pictures unchanged).
- Arrow tips longer than Manim's default tip length (0.35) are passed as `tip_length`, because
  Manim also caps a tip at that length.
- A force label moves out along its arrow by `(w − 1) × 0.15` scene units for `w > 1`, the extra
  half width of the thicker tip (found in the review: at `"thick"` the tip's corner touched the
  label).
- The legend swatch is `6 × w` wide and has opacity `o`.

**OpenGL** needs nothing extra. Opacities blend, and the thin-text wrapper only touches the
anti-aliasing width.

### D7. Order of work, and the baseline

1. The new look is implemented first (D1 to D3).
2. The review images of several systems are shown to the user before the baseline is recorded
   again with `FIELDLAB_UPDATE_BASELINE=1`.
3. The controls (D4 to D6) are built on the new baseline, so the baseline test proves that the
   explicit defaults (`text_size="medium"`, `width="normal"`, `opacity=1`) draw exactly the
   default look.

### D8. Tests

- **`tests/viz/test_style.py`** (no manim): the look constants, the words and factors, the range
  ends, the rejected values with their messages, and the setting fallback.
- **`tests/viz/test_look.py`** (`viz`, Cairo):
  - In the user's three-charge cross-section with labelled equipotentials and forces, the names
    and force labels are more than 2 × the height of the values.
  - The equipotential stroke width is below the field-line stroke width.
  - The largest sphere's radius is 1.5 % of the region, and field lines start within 1 % of the
    region from a sphere's surface.
  - No two kept values overlap, and no value overlaps a name or a force label. In 3D the centre
    distances respect D3.
  - Names have the highest `z_index`, and in a rendered frame the pixels at each name's centre
    are white (the name's colour), not the colour of an equipotential line.
- **`tests/viz/test_view_api.py` and `test_layers_api.py`:** the errors come from the call, the
  factors are stored, the `text_size` property works, and styles survive `compute()`.
- **`tests/viz/test_sizes_render.py`** (`viz`, Cairo):
  - Explicit defaults give the baseline hashes.
  - `"large"` gives 1.25 × every font size.
  - Names stay clear of their bodies at `"large"`, and the legend fits the frame at 3.
  - Width and opacity land on stroke and fill, labels and swatches, faded points multiply, and
    no polyline has a fill.
- **OpenGL and the window:**
  - The new look, `"large"` and half-transparent layers build under OpenGL, with names last in
    scene order.
  - With the fake window, `view.text_size = "large"` followed by `refresh()` rebuilds the scene
    and keeps the camera.

## Risks / Trade-offs

- **[Every existing picture changes]** → This is the user's choice. Review images of several
  systems (point charges, a dipole, a ring, an infinite line, book problem 4) are shown before
  the baseline is recorded again. The README and install guide need no new screenshots, because
  they have none.
- **[Small spheres hide a charge's sign]** At 1.5 % (and 0.6 % for the smallest charge at the 0.4
  floor) the colour is still visible in the comparison. → The review images check
  weak-next-to-strong charges.
- **[Fewer potential values near charges]** Students see fewer numbers there. → The values that
  are left are readable, and `levels=[...]` picks exact lines.
- **[`z_index` and Manim internals]** If a Manim upgrade changes how `z_index` is sorted, names fall
  under lines again (and point charges under force arrows). → The pixel test in `test_look.py` catches it.
- **[Large text crowds a 3D view]** → The clearances scale, names move out, and the range stops
  at 3. The review images include `"large"` and `2`.
- **[`set_opacity` fills open curves]** → Opacities go through stroke and fill parameters, and a
  test asserts that no polyline has a fill.
- **[Students expect a layer to change when they call it again]** → The docs say that a call adds
  a layer.

## Migration Plan

Existing scripts keep working, but draw the new look. The version rises to 0.4.0.dev0, so
`pip install --upgrade` picks it up. To roll back, revert the commit.
