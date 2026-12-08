# Proposal

## Why

An arrow drawn with `view.field_vectors(at=[...])` is usually the field the problem asks for, but
fieldlab sizes it like one cell of a grid: at most 8% of the region and at least 2.5%. In the
gallery, the one arrow at M in examples 009 and 019 is 5.3% of the region, and in 028 the arrow
at M is 2.5%, barely more than a dot. Sizes are also misleading when there are only a few points.
The layer's weakest arrow always gets the minimum length and the strongest the maximum, so in 028
the arrows at O and M differ by 3.2× although `|E|` differs only by 1.5×.

## What Changes

- Arrows at given points (`at=`) are longer. The strongest arrow of the layer is 15% of the
  region's largest side, and a single arrow gets that length too.
- The other arrows of an `at=` layer are measured against the strongest one, not against the
  layer's spread. Length and colour drop with the logarithm of the ratio, and an arrow ten or more
  times weaker gets a quarter of the longest length. So in 028 the arrow at M is about 86% of the
  arrow at O, not 31%.
- The tips of these arrows stay no larger than they are now (the tip of an 8% arrow), so a longer
  arrow gets a longer shaft, not a bigger head.
- When an arrow starts at a marked point (`view.point`), the point's label moves to the side away
  from the arrow, so the arrow does not cover it.
- When an arrow at a given point reaches past the end of an axis, that axis is drawn longer, so its
  arrowhead and label sit beyond the arrow. Found in 019, where the arrow at P runs along the x axis
  and covered the `x [cm]` label at any length that shows it clearly.
- Arrows on a grid (`field_vectors()` without `at=`) do not change, and neither does the Cairo
  baseline.
- The pictures of examples 009, 019 and 028 are made again. The example scripts do not change.

No breaking API changes. Views that use `at=` look different: their arrows are longer and their
colours follow the new scale.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `visual-layers`: the "Field vectors" requirement gets its own length and colour rule for arrows
  at given points. "Marked points" gains a rule that keeps a point's label clear of an arrow
  starting at that point.
- `system-view`: "Axes and units" gains a rule that an axis reaches past the arrows at given
  points.

## Impact

- `src/fieldlab/viz/geometry/vectors.py`: the length and colour rule for `at=` arrows.
- `src/fieldlab/viz/style.py`: the new size constants, which replace `EXPLICIT_CELL`.
- `src/fieldlab/viz/scene.py`: the arrow's tip cap, and placing a point's label away from an arrow
  starting at that point.
- `src/fieldlab/viz/view.py`: axes made longer to reach past arrows at given points.
- Tests: `tests/viz_geometry/test_vectors.py` and a scene test for the label.
- `examples/slike/zadatak_009.png`, `zadatak_019.png` and `zadatak_028.png`, made again with
  `scripts/gallery_images.py`.
- No new dependencies. A possible `length=` option on `field_vectors` is left for later.
