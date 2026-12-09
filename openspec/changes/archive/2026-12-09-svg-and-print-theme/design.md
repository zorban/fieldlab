# Design

## Context

- `View._render_file` renders a scene class under `manim.tempconfig` (Cairo renderer) and copies the
  file Manim wrote. `.png` uses `save_last_frame`. `FORMATS` maps suffixes to Manim formats.
- Manim's Cairo `Camera` draws every VMobject through one `cairo.Context`, which it gets from
  `get_cairo_context(pixel_array)`. That context's matrix maps scene units to pixels. Stroke widths
  are set in scene units (`cairo_line_width_multiple`), so they do not depend on the pixel size.
  `ThreeDCamera` projects points in `transform_points_pre_display` and sorts in
  `get_mobjects_to_display`, both before anything is drawn.
- Manim writes colours to Cairo with red and blue swapped (`set_cairo_context_color` passes
  `rgba[2::-1]`), because its pixel array is RGBA and Cairo's `FORMAT_ARGB32` stores BGRA on
  little-endian machines. The background is not drawn by Cairo: Manim fills the pixel array with
  `config.background_color`.
- A prototype (outside the repo) rendered book problems 4, 9 and 27.
  After the scene rendered, it drew `scene.mobjects` again with the scene's own camera onto a
  `cairo.SVGSurface`. It filled the background first and set the colours without the swap.
  Rasterised with cairosvg, the SVGs match the gallery PNGs in 3D and in a cross-section: about
  210 `<path>` elements, no `<image>`, and 0.55–0.69 MB at medium quality.
- Colours are module constants in `style.py` (`TEXT_COLOR`, `AXES_COLOR`, `LINE_COLOR`,
  `EQUIPOTENTIAL_COLOR`, `FORCE_COLOR`, `POINT_COLOR`, `MAGNITUDE_RAMP`, and the charge colours).
  `scene.py` reads them as `style.X` in about 25 places, and `rich_text`'s default colour argument
  is one of them. `_outlined` draws its outline in `config.background_color`. The window runs under
  its own `tempconfig` (OpenGL) and does not set a background.
- `alphabet` and `text_size` already follow this pattern: an argument of `System.view` and
  `View.__init__`, a default in `fieldlab.settings`, a `resolve_*` helper in `style.py`, and a
  checked property on `View`. `tests/viz/test_cairo_unchanged.py` guards the screen look byte for
  byte.

## Goals / Non-Goals

**Goals:**
- An SVG that is the PNG picture as vectors, made by the same scene code, so the two cannot drift
  apart.
- One switch for the colours that every output honours, with the screen look byte-identical to
  today's.

**Non-Goals:**
- Any per-theme change of geometry, size or opacity; a third theme; user-defined palettes (the
  palette is a plain object, so this can come later).

## Decisions

### D1. SVG: draw the finished scene again onto a Cairo SVG surface

A new module `fieldlab/viz/svg.py` has `write_svg(scene, path, background)`. It takes the camera
of a scene that has finished rendering and makes a `cairo.SVGSurface` of the camera's pixel size.
It paints the background (screen theme only: a print SVG is left transparent, so the page shows
through and an editor has no page-sized rectangle to select on a click), sets the camera's frame-to-pixel matrix (the same matrix as
`Camera.get_cairo_context`), and calls `camera.capture_mobjects(scene.mobjects)`. During that call
the camera hands out this context instead of one on its pixel array, and passes colours unswapped.
`_render_file` renders a `.svg` as it renders a `.png` (in the temporary directory), then calls
`write_svg` before the scene is dropped.

The camera is changed only for that one call, through a small subclass mixed into the scene's
existing camera class. The mixin overrides `get_cairo_context` and `set_cairo_context_color`, and
the camera is switched to it with `__class__` assignment inside a `try/finally`. Monkeypatching
bound methods would work too, but a subclass keeps the override visible and testable. Both the
plain `Camera` (cross-sections) and `_LayeredThreeDCamera` (3D) get the mixin, so z-index order and
3D projection are those of the PNG.

Alternatives considered:
- *Trace the PNG to vectors*: lossy and a new dependency.
- *Export each mobject's points to SVG ourselves*: re-implements Manim's drawing (gradients,
  background strokes, 3D shading, fixed-in-frame overlays) and would drift from the PNG.
- *Manim's own SVG output*: Manim CE 0.22 has none.

Writing the PNG first costs a fraction of a second at medium quality, and it lets the SVG code reuse
the PNG path unchanged, with nothing new to learn about Manim's other render modes.

### D2. The palette is an object chosen per view

`style.py` gets a frozen dataclass `Palette` with `background`, `text`, `axes`, `lines`,
`equipotentials`, `force`, `point`, `magnitude_ramp`, `positive`, `negative` and `neutral`, and two
instances, `SCREEN` (today's constants) and `PRINT`. Its `charge_color` and `magnitude_color`
become methods, or functions that take a palette. The old module constants stay as aliases of
`SCREEN`'s fields, so code and tests that import them keep working. `THEMES = {"screen": SCREEN,
"print": PRINT}` and `resolve_theme(value)` follow `resolve_alphabet`.

The builder gets `self.p = palette` from the computed view (`ComputedView.theme`). Every
`style.X_COLOR` in `scene.py` becomes `self.p.x`, and `rich_text` takes a colour from its caller.
`_outlined` uses `self.p.background` instead of `config.background_color`, so label outlines are
white in print. The builder sets the background itself at the start of `build()`: the Cairo
camera's `background_color` (then `init_background()` and `reset()`), or the OpenGL renderer's.
This covers `show()`, `render()`, `scene_class()` rendered by Manim directly, the window, and the
window's `refresh()` alike. Setting `background_color` in each `tempconfig` was the first plan,
but it would miss `scene_class()` and a theme changed before `refresh()`.

Alternative: swap the module constants while rendering. That is global state, it breaks when two
views with different themes are rendered in one session, and it is invisible in tests.

### D3. Print colours

Starting values, chosen for contrast on white at the opacity each element is drawn with (field
lines and equipotentials at the default 0.7), and for distinct lightness on a greyscale copy:

| Element | Screen | Print | Contrast on white (print) |
|---|---|---|---|
| background | `#000000` | `#FFFFFF` | |
| text, names, point markers | `#FFFFFF` | `#000000` | 21:1 |
| axes | `#BDBDBD` | `#616161` | 6.2:1 |
| field lines | `#FFD54F` | `#8D5E00` (dark amber) | 3.1:1 at 0.7 |
| equipotentials | `#4DD0E1` | `#006E78` (dark teal) | 3.3:1 at 0.7 |
| forces | `#E040FB` | `#9C27B0` (dark magenta) | 6.3:1 |
| vectors, weak → strong | violet → yellow | `#35B779` → `#440154` (viridis, light → dark) | 2.6 → 15:1 |
| charges + / − / 0 | `#E53935` / `#1E88E5` / `#9E9E9E` | the same | |

The magnitude ramp is reversed in lightness for print, so that strong arrows are dark on white as
they are bright on black. Its weakest end is below 3:1, but those are the shortest, least important
arrows, and they are still seen against white. The values are tuned during implementation by
looking at the gallery problems in print, keeping the 3:1 rule of the spec. A test computes the
contrast of each palette colour against white, so the rule cannot regress.

### D4. `theme` is a view setting like `text_size`

`System.view(theme=None)` is passed to `View`, which stores `style.resolve_theme(theme)`
(`None` → `fieldlab.settings.theme`, default `"screen"`). `view.theme` is a property whose setter
checks before assigning, so a wrong value leaves the view unchanged. `compute()` puts the palette in
`ComputedView`, so `refresh()` in the window picks up a new theme, as it does for `text_size`. The
view's `repr` does not mention the theme: the picture shows it, and no key changes it silently.

### D5. Jupyter

`_display` shows `.svg` with `IPython.display.SVG(filename=...)`.

## Risks / Trade-offs

- [Manim internals: `get_cairo_context`, `set_cairo_context_color`, `capture_mobjects` are not
  public API, and `viz` allows `manim>=0.19` (the lock has 0.22.1)] → FieldLab already subclasses
  the camera. A test renders an SVG, rasterises it with `cairosvg` (a new **dev-only** dependency;
  it uses the libcairo that pycairo already needs), and compares it with the PNG, so a Manim
  version that breaks this fails loudly. A cheaper test checks that the file has `<path>`s, no
  `<image>`, and the right `width`/`height`.
- [The colour swap depends on byte order] → Manim's own swap assumes little-endian too, and the
  SVG test above catches a wrong order (red and blue exchanged).
- [Image mobjects or point clouds would not be vector] → FieldLab draws none. If one appears later,
  Cairo embeds it as an `<image>`, which the always-on test flags.
- [SVG size, about 0.6 MB per picture] → Acceptable for documents. Dense field-vector grids will be
  larger; not optimised now.
- [Print colours on a greyscale copy: field lines and equipotentials have similar grey] → They
  differ in width and arrowheads, as on screen; a greyscale-only theme is a non-goal.
- [Text as outlines cannot be edited as text] → Stated in the docs; labels can still be deleted,
  moved and recoloured as shapes.

## Migration Plan

Nothing to migrate: `theme="screen"` is the default and draws byte-identical pictures, and
`.svg` is a new suffix. Version 0.8.0.dev0.
