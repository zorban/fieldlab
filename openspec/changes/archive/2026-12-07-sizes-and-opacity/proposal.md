# Proposal

## Why

FieldLab's pictures give every element about the same weight:
- names are 26 pt and potential values 18 pt
- equipotential lines are almost as heavy as field lines
- a point charge is a sphere 3 % of the region wide, although in theory it has no size

In a cross-section with labelled equipotentials, the values (750 kV, 1 MV, ...) and the rings around
the charges crowd out what the problem is about: the charges `Q` and the forces `F`. In 3D the names
are even drawn underneath the equipotential lines.

The user compared three candidate looks on their own charges (A: today, B: hierarchy, C: tiny
charges) and chose B as the new default. They also asked to be able to change sizes, line widths
and transparency themselves, using common named sizes.

## What Changes

- **A new default look (B)**, so the important things stand out:
  - Source names, point names and force labels are larger (30 instead of 26).
  - Potential values are much smaller (13 instead of 18), and tick values a little smaller (14
    instead of 16, axis labels 18 instead of 20).
  - Forces are magenta instead of orange, so they no longer blend into the yellow field lines.
  - Equipotential lines are thin (1.2 instead of 2), and field lines a little thinner (2 instead
    of 2.5). Vectors and forces keep their widths.
  - Point charges are half as large: the largest is 1.5 % of the region instead of 3 %. Field
    lines start at the smaller spheres.
  - Names are always drawn on top of lines and surfaces, also in 3D. Point charges are drawn
    above lines and arrows, under the names, so a force arrow does not hide a weak charge.
  - Potential values that would overlap another value, a name or a force label are left out,
    as tick values already are.
  - The title keeps its size. The legend is smaller (13 instead of 20) and moves to the bottom
    right corner.
  - **Pictures change:** every existing image looks different. This is intended, and the Cairo
    baseline is recorded again from the new look.
- **Text size** for a whole view: `System.view(text_size=...)`.
  - The words are `"small"`, `"medium"` (the default look) and `"large"`, or a number is a scale
    factor.
  - It scales all text together, keeping the new hierarchy.
  - `fieldlab.settings.text_size` sets the default for new views.
  - `view.text_size = ...` changes it for an existing view, so it also works with `refresh()` in
    the window.
- **Line width and opacity** for each layer:
  - `width=` and `opacity=` on `field_vectors`, `field_lines`, `equipotentials` and `forces`, and
    `opacity=` on `point`.
  - `width` is `"thin"`, `"normal"` (the default look) or `"thick"`, or a number is a scale
    factor.
  - `opacity` is greater than 0 and at most 1. Field lines and equipotentials are drawn at 0.7
    by default, so the field stays behind the charges and forces; the other layers are solid.
  - The layer's labels and legend swatch follow its opacity, and the swatch also follows its width.
- Wrong values raise `InvalidInputError` that lists the allowed words and ranges.
- Everything applies in `show()`, `render()`, `scene_class()` and `window()`.
- README, the install guide (Serbian Latin) and the roadmap in `docs/idea.md` describe the options.
  The version rises to 0.4.0.dev0.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `visual-layers`:
  - a new requirement for the default look (sizes, widths, charge size, names on top)
  - a new requirement for each layer's line width and opacity
  - the Equipotentials requirement changes: overlapping potential values are left out
- `system-view`: a new requirement for the view's text size and its setting.

## Impact

- **Code:**
  - `fieldlab/viz/style.py`: the new sizes, the charge radius, the size and width words, and the
    argument checks.
  - `fieldlab/settings.py`: `text_size`.
  - `fieldlab/viz/view.py`: the new arguments and the `text_size` property, carried into the
    computed view.
  - `fieldlab/viz/scene.py`: the default sizes and widths, names drawn on top, the value overlap
    filter, the scaling factors and the legend swatches.
- **API:** additive. Existing calls keep working, but draw the new default look.
- **Tests:** the Cairo baseline is recorded again once, from look B, and from then on it guards
  the controls. There are new tests for the look, the arguments and the rendering.
- **Docs:** README, `docs/instalacija.md`, `docs/idea.md` (roadmap row 2c).
- **Version:** 0.3.0.dev0 → 0.4.0.dev0.
