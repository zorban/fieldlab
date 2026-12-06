# Design

## Context

See proposal.md for the motivation and the two specs (`system-view`, `visual-layers`) for the
required behaviour. The current state that shapes the approach:

- `fieldlab.viz` has only `require_manim()`, the Serbian `TexTemplate` (`tex.py`) and the hello
  scene. Nothing in `fieldlab/__init__.py` imports it, and a subprocess test checks that calculations
  leave `manim` out of `sys.modules`.
- The development venv has Manim CE 0.22.1 (Cairo renderer). Manim can write the last frame as a PNG
  (`format="png"`), a GIF (`format="gif"`) or an MP4. `manim.utils.file_ops.open_file` opens a file
  in the OS viewer. `Surface` is a `VGroup` of polygon faces, so faces can be coloured one by one.
- `System.E/V` accept an N×3 array and are vectorised over points. The cost per point varies a lot
  by source (measured on this machine with 1000 random points):

  | Source | ms per point |
  |---|---|
  | point, uniform segment, line, uniform ring, uniform strip, uniform sphere, uniform ball | < 0.001 |
  | arc (off axis) | 0.6 |
  | disc (off axis) | 1.0 |
  | disc with `rho_s(r)` | 1.6 |
  | sphere with `rho_s(θ)` | 2.4 |
  | segment with `Q_prime(x)` | 2 (181 when the density is 0 everywhere on it) |

  Tracing field lines needs about 10⁴ evaluations, and an equipotential grid about 10⁴ more. The slow
  sources would take tens of seconds to minutes. (The 181 ms case was a segment along the z axis
  with `Q_prime = Q0·x`, which is zero on the whole segment: the adaptive integral with `epsabs = 0`
  cannot converge on an all-zero integrand. It was found while implementing.)
- On-screen text is Serbian Cyrillic by default (see the system-view spec). This machine's TeX Live has
  `cm-super` but not the T2A encoding (`t2aenc.def`, from `texlive-lang-cyrillic`), so Cyrillic cannot
  go through LaTeX without an extra package on every student machine. Manim's Pango-based `Text`
  (manimpango is already a manim dependency) rendered "Линије електричног поља — Ђ ђ Ћ ћ Љ љ Њ њ Џ џ
  Ј ј" correctly with system fonts in a test render, and placed next to a `MathTex` symbol it lines up
  well ("Сила на F⃗_Q₃").
- Every finite source has `charge_elements(n)`: quadrature nodes with density-weighted charges,
  refined by `n`. The strip has no such method, because it is infinite.

## Goals / Non-Goals

**Goals:**
- Keep all the numerical work of drawing (sampling, tracing, contouring, scaling) free of manim, so
  that it can be unit-tested quickly and reused for other fields later (idea §6).
- Make manim the last step: one module turns finished geometry, in metres, into Mobjects.
- Use one visual approximation for slow sources that has a known error, not a separate shortcut for
  each layer.

**Non-Goals:**
- Making `System.E/V` themselves faster. The slow exact paths, including the all-zero-density case
  of the non-uniform segment (181 ms per point), are a phase 1 issue. Drawing avoids them here; a
  later change can fix the exact path.
- The OpenGL renderer, interactive windows and live parameter sliders.
- Golden-image comparison of rendered frames. That is too fragile across platforms and LaTeX
  versions, so rendering is tested with smoke tests, and the geometry is tested with numbers.

## Decisions

### D1. Module layout: manim-free geometry, one manim module
```
src/fieldlab/viz/
  __init__.py      require_manim (unchanged)
  tex.py           Serbian TexTemplate (unchanged; reused)
  hello.py         unchanged
  view.py          View: options, layer specs, show/render, Jupyter display      [imports manim lazily]
  scene.py         build the Manim scene class from a View's computed geometry   [the only Mobject code]
  region.py        Region, automatic region, cross-section plane parsing, unit and tick choice
  sampling.py      FieldSampler: fast E and V for drawing (D4)
  shapes.py        drawable geometry for each source: primitives, cuts, projections, label anchors
  style.py         colours, sizes, colour ramps, on-screen texts in both alphabets, SI number formatting
  labels.py        names to TeX (Q3 → Q_{3}), escaping
  geometry/
    vectors.py     grid and explicit points → arrows (start, direction, length, colour value)
    lines.py       seeding and tracing of field lines
    contours.py    equipotential polylines and label positions
    forces.py      force arrows and components
```
Everything except `view.py` (its show and render methods) and `scene.py` imports only numpy, scipy,
contourpy and fieldlab. Each `geometry/*` function takes a sampler (vector and scalar callables plus
a distance-to-body callable), not a `System`. This is the "works with any field" boundary from
idea §6.
*Alternative:* build Mobjects directly in each layer. Rejected: every test would need manim and
LaTeX, and a magnetic field could not reuse the code later.

### D2. A View is declarative; geometry is computed at show/render time
`System.view(cross_section=None, region=None, legend=True, labels=True, alphabet=None)` imports
`fieldlab.viz.view`
inside the method, calls `require_manim()` (so the error comes early, as the spec asks) and returns a
`View`. Each layer method checks its arguments straight away: it parses planes, converts `at` points
with `as_point`, checks that `on` sources are in the system and finite, and checks reference rules.
It then appends a small frozen layer spec and returns `self`. `show()` and `render()` call
`View.compute()`, which builds a `Region` and a `FieldSampler` from the system *as it is now*, runs
each layer's geometry function and returns a `ComputedView` (plain dataclasses in metres). Only then
does `scene.py` turn it into Mobjects. The argument checks run again in `compute()`, because the
system may have changed since the layer was added.
*Why:* the spec requires that sources added after `view()` appear. Separating the computing from the
drawing also lets the tests check `ComputedView` without rendering.

### D3. Region, screen mapping, axes and units
- **Automatic region:** `shapes.extent_points(source)` gives a few points per finite body: the
  position, the endpoints, points on the circle, or the bounding-box corners. An infinite body gives
  its point nearest to the centre of the finite points, and a strip gives both edges of its width
  there. With only infinite bodies, the points are the nearest points between pairs of bodies. Each
  side of the bounding box is then widened to at least 50% of the largest side, a margin of 40% of the
  largest side is added on each end, and the box is centred. When all points coincide (a single point
  charge, a single line), the half-width is 1 m.
- **Mapping:** one uniform scale so that the largest side is 6 Manim units. The region's centre goes
  to the scene origin.
- **Cross-section plane:** the regex `^\s*([xyz])\s*=\s*([-+0-9.eE]+)\s*$` or a pair `(axis, value)`,
  where the value goes through `as_input`. The in-plane axes keep a right-handed screen layout:
  `z=c` → (x right, y up); `y=c` → (x right, z up); `x=c` → (y right, z up).
- **Unit:** the smallest of mm, cm and m in which the largest side is below 100 units. The ticks use a
  "nice" step (1, 2, 2.5 or 5 × 10ᵏ in that unit) that gives 4 to 6 ticks, or the count nearest
  to 5 when no such step exists (±15 gives 3 or 7).

### D4. FieldSampler: exact where cheap, element sums where slow
A new internal, read-only property `Source.vectorised` is True when `E_num`/`V_num` are closed-form
array expressions for this instance (point, line, and uniform segment, ring, strip, sphere and ball).
It does not change the source contract or any result. For each source, the sampler uses:
- **vectorised:** `E_num`/`V_num` directly;
- **ball with `rho(r)`:** a radial table. The exact `E_r(r)` and `V(r)` are computed at 400 radii
  (dense near `a`) up to the region's farthest corner, and interpolated with a cubic spline;
- **other finite bodies:** sums of point charges over `charge_elements(n)`, at several levels
  (`n = 16, 64, 256`, and up to the finest level needed). Each point uses the coarsest level whose
  node spacing (about body size / n) is at most a third of the point's distance to the body
  (`SPACING_FACTOR = 3`: with 2 the worst case, a `cos φ` ring, was at 6e-4; with 3 every source
  kind is below 5e-5). The finest
  level is chosen so that this holds at the minimum drawing distance `d_min = 1%` of the region's
  largest side;
- **non-uniform strip:** a sum of infinite lines. A new internal `Strip.line_elements(n)` puts
  Gauss–Legendre nodes across the width, each with `Q′ = ρ_s(u)·w`, and they are evaluated with the
  infinite line's vectorised kernel, using the same levels.

Points are evaluated in chunks, so that the node×point arrays stay under about 50 MB. The
proxy is used for both the point and the reference point, so `V(P) − V(ref)` uses one gauge. Explicit
`at=` arrows bypass the sampler and call `System.E`. A test checks the 1e-3 bound for every source
kind, uniform and non-uniform, at random points beyond `d_min`. Two parameters (the spacing factor and
the level list) are tuned until it passes.
*Alternatives:* (a) interpolate `E` from a precomputed 3D grid: simple, but inaccurate near charges,
which is where field lines start; (b) rewrite the slow exact paths with vectorised fixed-order
quadrature: this changes phase 1's verified code and its 1e-6 accuracy contract, which is out of
scope here.

### D5. Field vectors
The grid has `density` points per axis (defaults: 6 in 3D, 15 in a cross-section), at the centres of
equal cells, so that no point lies on the region's boundary. Points within `d_min` of a body whose `E`
is singular are dropped. Inside a ball they are kept. The length is
`L = L_min + (L_max − L_min)·clip((log|E| − log E_lo)/(log E_hi − log E_lo), 0, 1)`, where `E_lo` and
`E_hi` are the 5th and 95th percentiles of `|E|` in the layer, `L_max = 0.8 × cell size` and
`L_min = 0.25 × cell size`. The same normalised value picks the colour from a perceptual ramp (dark
violet → yellow). Explicit points use a cell size of 10% of the region. In a cross-section the
out-of-plane component is removed before the length is computed (D9).

### D6. Field lines
- **Seeding:** each body gets `n_i = round(count·|Q_i|/max|Q|)` lines. For an infinite body, `Q_i` is
  the charge on its visible part (`Q′·L` or `ρ_s·w·L`). Point charges get seeds on a Fibonacci
  sphere (3D), or on a circle (in a cross-section, or with `plane=`), at radius
  `max(d_min, drawn sphere radius)`. Distributed bodies take seeds from their charge elements by
  stratified sampling over the cumulative `|dq|` of the source sign. Each seed is moved off the body by
  `d_min` along the local field direction. A ball is seeded on its surface. Defaults: `count = 16` in
  3D and 12 in a cross-section.
- **Direction rule:** seed from positive bodies and trace along `E`. When `|ΣQ⁻| > ΣQ⁺`, seed from
  negative bodies instead and trace along `−E`. A body with a density of both signs seeds only from
  the parts of the chosen sign.
- **Tracing:** all active lines are traced together with classic RK4 on the unit field `dP/ds = Ê`
  (arc-length steps). The step is `h = clip(0.25 × distance to the nearest body, d_min/4, 2% of the
  region)`, so that lines slow down before they reach a body. A line stops when it comes within `d_min`
  of a body (any body, its own included, once it has travelled `2·d_min`), when it leaves the region by
  more than 2%, when it is longer than 3 region diagonals, when `|E|` falls below 1e-9 of the layer's
  median (a null point), or after 4000 steps. Vectorising over the lines means one sampler call per
  step for all lines.
- **Output:** polylines decimated to at most 200 vertices (Douglas–Peucker with tolerance 0.2% of the
  region), and arrowhead positions at the middle of each line's arc length plus one every 40% of the
  region along longer lines.
- **Cross-section:** the tracing uses the in-plane part of `E` and stays in 2D. With `plane=` in 3D,
  only the seeds are restricted to the plane; the tracing is in 3D.

### D7. Equipotentials
`V` is sampled on a grid in the plane (160×160 in a cross-section, 120×120 for a plane in 3D). Grid
nodes within `d_min` of a body where `V` is singular are masked. Automatic levels use the 5th–95th
percentile range `[lo, hi]` of the unmasked values, the step `ΔV = nice((hi − lo)/levels)` (default 12
levels), and every multiple of `ΔV` in `[lo, hi]`. This includes `V = 0` whenever the range contains
it, as the spec asks, and gives round numbers for the labels. contourpy (`line_type=Separate`) gives
the polylines. Each vertex is then corrected with up to three Newton steps along `∇V = −E`
(`P ← P + (V(P) − level)·E/|E|²`, projected back onto the plane). This makes the 1e-3 level accuracy
independent of the grid resolution near charges. A label goes at the vertex of each line that is
farthest from all bodies, as `V = 1,2 kV`. The labels use a decimal comma, as in the course, and
`style.format_si` for the SI prefixes.
The reference rule: with an infinite source and no reference, the automatic levels use the sampler's
raw gauge, which gives correct shapes, and `labels=True` or explicit levels raise
`ReferenceRequiredError` when the layer method is called.

### D8. Forces
The forces come from `System.force_on` (exact). The start point is a point charge's position, or
`Σ|dq|·p / Σ|dq|` over `charge_elements(64)` for a body. The common scale is chosen so that the
longest arrow is 25% of the region's largest side. A force is drawn as zero when
`|F| ≤ 1e-9·Σₖ|Fₖ|`, where `Fₖ` is the force from each other source alone. These are computed by
calling `force_on` on a temporary two-source copy of the system, which is cheap for the point charges
that make up most cases. Components are drawn as dashed arrows from the same start, when
`|F_i| ≥ 1e-3·|F|`.

### D9. Cross-sections: cuts, projections and the projection warning
`shapes.py` describes each body as primitives in metres: `Dot`, `Polyline` (with a density value per
vertex), `Mesh` (vertices, triangles, a value per face) and `SolidBall`. `cut(plane)` gives:
- polylines crossing the plane → dots at the crossings;
- polylines lying in the plane → the polylines themselves;
- meshes → the triangle–plane intersection segments, joined into polylines;
- a ball → a filled disc of radius `√(a² − d²)`.

A body with no cut and not in the plane is drawn by `project(plane)`, at 35% opacity. In
cross-section layers, the sampler's `E` at the layer's points is split into in-plane and normal parts.
If `max(|E_n|/|E|) > 0.01`, a `FieldLabWarning` (a new `UserWarning` subclass in `errors.py`) is raised
with `stacklevel` pointing at the user's call. The warning is emitted at compute time, which is the
first time the values are known.

### D10. Bodies, colours and labels
- **Colours:** red `#E53935` for positive, blue `#1E88E5` for negative and grey `#9E9E9E` for zero.
  Non-uniform bodies use a diverging ramp red ↔ grey ↔ blue, normalised by the body's own
  `max|density|`. This colours tube segments for curves and faces for meshes.
- **Sizes:** the point-charge radius is `0.03·S·max(0.4, (|Q|/Q_max)^{1/3})`, where `S` is the
  region's largest side. Tubes are drawn with a stroke width rather than as 3D cylinders (D11).
- **Infinite bodies:** the last 15% of the region at each end is split into 6 pieces, with opacity
  falling to 0.
- **Labels:** the anchor is the body's label point (its position, the midpoint of a segment, the
  outermost point of a ring) moved by 5% of the region away from the system's centre. In 3D the labels
  are fixed in orientation (`add_fixed_orientation_mobjects`), so they always face the camera. Names go
  through `labels.to_tex` (`Q3` → `Q_{3}`, `Q_ab` → `Q_{ab}`; any other characters are escaped).

### D11. Scene construction and rendering performance
`scene.py` makes a `ThreeDScene` subclass for 3D views and a plain `Scene` subclass for
cross-sections. `construct()` adds the axes and bodies, then each layer in the order of the calls,
then the title and legend (fixed in frame), then the 3D orbit. A class attribute `animate` (False for
`show()` and `.png`) decides whether each step is `play(Create/FadeIn/GrowArrow, run_time=1)` or a
plain `add`. With the Cairo renderer, 3D `Surface`s are drawn polygon by polygon. Therefore only
bodies are surfaces, at a low resolution (16×24 for spheres), and arrows, field lines, contours and
tubes are flat `VMobject`s placed in 3D. They look slightly flat when seen edge-on, but they render
10–100× faster than `Arrow3D`/`Line3D`. The orbit is `begin_ambient_camera_rotation` for one full turn
(8 s).
`scene_class()` returns the class itself, and its `construct` is a normal method, so subclasses can
call `super().construct()` and continue.

### D12. show(), render() and Jupyter
- `show(open=True)`: runs under `tempconfig({"quality": "low_quality", "format": "png",
  "media_dir": "media", "output_file": "fieldlab_preview", "disable_caching": True,
  "verbosity": "WARNING", "progress_bar": "none"})` and returns the PNG path.
- `render(path, quality="medium")`: the suffix and quality are checked first. Then it renders into
  `media/fieldlab/` with the matching `format`, and copies the result to `path`, overwriting any
  existing file. It returns `Path(path).resolve()`.
- **Jupyter detection:** `IPython` is imported only if it is already in `sys.modules`, and the check is
  that `get_ipython()` has the `kernel` attribute. Notebooks get `IPython.display.Image` for PNG and GIF,
  and `Video(embed=True)` for MP4. Scripts call `open_file()` for `show(open=True)`. `render()` never
  opens a viewer outside Jupyter.

### D13. Serbian text: two alphabets, two engines
- **Texts:** `style.TEXTS[alphabet][key]` holds every on-screen phrase in both alphabets, with
  `{placeholders}` for symbols:

  | key | Cyrillic | Latin |
  |---|---|---|
  | `vectors` | Вектори електричног поља (дужина и боја: јачина) | Vektori električnog polja (dužina i boja: jačina) |
  | `lines` | Линије електричног поља | Linije električnog polja |
  | `equipotentials` | Еквипотенцијалне линије | Ekvipotencijalne linije |
  | `force` | Сила на {name} | Sila na {name} |
  | `point` | Тачка {name} | Tačka {name} |
  | `section` | Пресек {axis} = {value} | Presek {axis} = {value} |

  Nothing is transliterated automatically: both columns are written by hand, so the wording can be
  corrected in either alphabet. A test checks that every key exists in both and that each Latin string
  has no Cyrillic letters (and each Cyrillic string has no Latin letters outside its placeholders).
- **Choosing the alphabet:** `View` takes `alphabet` from its argument, otherwise from
  `fieldlab.settings.alphabet` when the view is created, otherwise `"cyrillic"`. The value is
  checked in `System.view`. The setting lives in `fieldlab/settings.py` beside `formula_time_limit`,
  so changing it does not import manim.
- **Typesetting:** prose goes through Manim `MarkupText` (Pango) in one sans-serif family
  (`style.TEXT_FONT`, with Pango's own fallback), wrapped in `<span lang="sr">` so fonts with Serbian
  local forms use them. Symbols (`{name}`, `{axis}`, `{value}` with its unit, formulas, axis letters)
  are `MathTex` with the existing `serbian_tex_template()`, so Latin names such as `Đ` still work. A
  helper `scene.rich_text(template, **symbols)` splits the template at the placeholders and at `$…$`
  (for user titles), builds a `Text` or `MathTex` for each part, and arranges them in a row aligned on
  the text baseline. Latin prose also goes through Pango, so both alphabets look the same.
- *Alternative:* LaTeX for everything (`\usepackage[T2A,T1]{fontenc}`). Text and math would share
  one look, but every student would need Cyrillic LaTeX support (`texlive-lang-cyrillic` on Linux,
  `tlmgr install cyrillic` on BasicTeX, on-demand packages in MiKTeX). The doctor, the install guide and
  the project-setup spec would all change, for a cosmetic gain. It was rejected; the user chose Pango.
- The phase 1 hello scene keeps its Latin LaTeX label: it tests the LaTeX setup, not the view.

### D14. Dependencies and packaging
`contourpy>=1.2` is added to the `viz` extra and to the `dev` group, so the geometry tests run in the
development environment even though contourpy is a rendering dependency. contourpy is BSD-licensed,
is the contouring engine behind matplotlib, and has wheels for cp312 and cp313 on Windows, macOS and
Linux. IPython is not a dependency.
*Alternative:* our own marching squares. That is about 100 lines, but saddle cells and joining
segments into lines are easy to get subtly wrong. Since the Newton correction (D7) handles accuracy,
contourpy only needs to get the topology right, and it is reliable at that.

### D15. Tests
- **Manim-free** (`tests/viz_geometry/`, always run): sampler accuracy for every source kind against
  `System.E/V`; region (automatic, explicit, invalid, unit and ticks); plane parsing; cuts (strip →
  segment, line → dot, ball → disc, off-plane → projection); vectors (direction ≤ 1°, equal log steps,
  dropped grid points); field lines (tangency ≤ 2° at the midpoint of every segment, dipole endings,
  16/8 counts, negative-only direction); contours (levels at the vertices, the zero line on the y axis
  for the dipole); forces (direction, 1:2 lengths, components, zero force); warnings; reference errors;
  name to TeX conversion.
- **Rendering** (`tests/viz/`, marked `viz`): `show(open=False)` for 3D and for a cross-section;
  `render` to `.png`, `.gif` and `.mp4` at low quality in a temporary directory; the `scene_class()`
  subclass; rendering every `TEXTS` entry in both alphabets and a title with all Serbian-specific
  letters of each alphabet; and a subprocess test with `sys.modules['manim'] = None` that
  checks the `fieldlab[viz]` hint from `System.view()`.
- **Slow** (marked `slow`): the 20 s budget for the non-uniform segment layers.
- **Review images:** a script `scripts/render_review.py` writes PNGs of about 8 typical systems to
  `media/review/`, so a person can look at them before the change is archived. The images are not
  committed.

## Risks / Trade-offs

- [3D rendering is slow with the Cairo renderer for busy scenes] → flat VMobjects for everything
  except bodies (D11), low-resolution surfaces, and a modest default arrow count (6³ = 216 in 3D). A
  medium-quality orbit of book problem 4 is expected to take under 2 minutes. Measured: 31 s for
  `render("zadatak_004.mp4")` with field lines, equipotentials and the force on Q₃ (13.4 s of
  video), and about 5 s for a `show()` preview, on a 32-thread Linux desktop; a student laptop
  may take two to four times longer.
- [Flat arrows and lines look thin when seen edge-on in 3D] → the default camera is oblique, and
  the orbit shows the scene from every side. `Arrow3D` can be revisited when the OpenGL renderer is
  stable enough.
- [The element-sum proxy has visible "grain" very close to a distributed body] → nothing is drawn
  closer than `d_min`, and the levels are refined with distance (D4). The 1e-3 test covers the
  boundary.
- [3D field lines from a Fibonacci sphere look cluttered for coplanar systems] → `plane=` limits the
  seeds. The gallery (phase 3) will show when to use it.
- [Newton correction of contour vertices can jump to another branch near saddle points] → the step
  is limited to 10% of the grid spacing; if a vertex does not converge it keeps its contourpy position,
  and the test tolerance applies only to converged vertices, with the count of non-converged vertices
  required to be below 1%.
- [Students on Windows without MiKTeX's on-demand package install get a LaTeX error at the first
  symbol label] → the guide already tells them to allow on-demand installs; the error message from
  `show()` adds a pointer to `python -m fieldlab.doctor --viz`.
- [A minimal Linux install has no font with Cyrillic glyphs, so Pango draws empty boxes] → Windows and
  macOS system fonts and the usual Linux desktop fonts (DejaVu, Noto) all cover Serbian Cyrillic; the
  guide's Linux section lists `fonts-dejavu` among the packages, and `alphabet="latin"` is the fallback.
- [Pango text and LaTeX symbols in one label sit on slightly different baselines or sizes] →
  `rich_text` aligns them on the baseline and scales the MathTex to the text's x-height; the review
  images (task 12.1) check both alphabets.
- [The Jupyter check may miss non-standard frontends] → in that case `show()` behaves like in a script
  (it opens the file), which still works.

## Migration Plan

This change only adds code: no existing API or result changes, so there is nothing to migrate. The
`viz` extra gains contourpy, so students re-run `pip install "fieldlab[viz] @ git+…"`. The guide's
"first picture" section says so. To roll back, revert the change. The physics layer is untouched,
apart from the internal `Source.vectorised` flag and `Strip.line_elements`.

## Open Questions

- Default colours on the dark Manim background versus a light background for printing. A light theme
  is out of scope, but the palette in `style.py` is the single place to change it later.
- The exact default counts (arrows per axis, lines per charge, contour levels) may be tuned after the
  review images and the first gallery examples. These are defaults only and do not change the specs.
