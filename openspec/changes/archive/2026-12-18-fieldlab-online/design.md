# Design

## Context

See proposal.md for why. What the trial of 2026-12-18 established (Pyodide 314.0.8, Python 3.14):

- `View.compute()` returns a `ComputedView` (region, bodies, layers, axes, title, legend, palette,
  styles) without Manim objects. Only `require_manim()` in `View.__init__` stands in the way.
- numpy, scipy, sympy and contourpy are in Pyodide's distribution. First visit: 28 MB and 14 s on a
  fast desktop; later visits 6 s. The examples' results match, and their geometry to about 1e-15.
- Pyodide has no processes, so `symint.integrate` returns None there and every formula for
  non-uniform charge is lost. Such formulas take 6 to 8 times as long as on the same computer.

Texts in a `ComputedView` are parts marked as words or LaTeX (`labels.template_parts`), and names carry
LaTeX (`name_tex`). Manim draws LaTeX; the page needs something else to.

## Goals / Non-Goals

**Goals:**
- One source of geometry: the page draws what `compute()` returns and decides nothing about physics,
  positions, colours or texts.
- Programs need no change, so an example copied from the page runs on a computer and the reverse.
- The Python side can be tested without a browser.
- The site is plain files that any web server can host.

**Non-Goals:**
- Sharing drawing code with the Manim scene, or matching it pixel for pixel.

## Decisions

**D1. Everything runs in the browser, published on GitHub Pages.** The alternative, a server on our
computer behind a tunnel, would run strangers' programs there and stop when it is off (backlog,
idea 2). Pages was the user's choice over the VPS: free, nothing to maintain, updated from `main`.
Pages cannot set HTTP headers, so the design must not need `SharedArrayBuffer`, which requires them.

**D2. Python runs in a Web Worker, and Stop ends the worker.** The page stays usable during a run.
Without `SharedArrayBuffer` a running program cannot be interrupted, so Stop terminates the worker and
starts a new one, which takes a few seconds from the cache; the page says so. Output is sent
to the page at once, so nothing printed is lost when the worker is ended, and the page shows it once per
frame, so that a printing loop cannot flood it. The limit of 100 000 characters is applied in the
worker.

While Python loads, the worker keeps a timer ticking. Without it, WebKit sometimes does not wake the
worker after compiling a piece of Python, and loading stops for good (8 of 240 loads in a test; 0 of 240
with the timer).

**D3. A run is a fresh script.** The worker compiles the program with the file name `program.py`
and executes it in a new module registered as `__main__`, then restores `fieldlab.settings` to the
page's defaults. Formulas already integrated stay cached, which changes no result. The traceback is
cut to the frames from `program.py`; the full one is behind a "more" control.

**D4. `fieldlab.viz.online` connects views to a page.** It has `connect(show)`, called by
`web/runner.py` in the worker, `describe(view)` and `to_json(view)`. While a page is connected:
- `View.__init__` skips `require_manim()`;
- `show()` and `window()` send `to_json(self)` to the page and return None (`show()` returns a path
  on a computer, but there is no file here);
- `render()` and `scene_class()` raise `NotSupportedError` with the guide's address.

An explicit connection is used rather than testing `sys.platform == "emscripten"`, so ordinary tests can
connect a function and check all of it, and a computer without Manim still gets its helpful error.

**D5. The JSON is a small, versioned drawing description**, not a dump of the dataclasses: `version`,
`mode` (`3d` or `plane`), camera, colours, title and legend as text parts, and two flat lists, `items`
(lines, triangles, balls and discs, in scene units and with final colours) and `labels`. Arrowheads, tick
marks, dashes and label places are worked out in Python, so the page decides nothing about them. Only what
depends on a text's size on the screen is left to the page: which tick values and potentials to leave out,
and on which side of a point its name goes. The axes, legend, names and title are always sent, with which
of them the view has on, so the page's buttons need no Python. The builder in `viz/scene.py` is the
reference: the constants both need are in `style.py`, the mapping to scene units in `viz/mapping.py`, the
Cairo baseline test proves that Manim's pictures stay the same, and
`tests/viz/test_online_like_manim.py` compares the two drawings of the five examples.

**D6. three.js draws, with HTML labels over it.** It handles meshes, transparency and cameras, and wide
lines through its `Line2` add-on. Names, ticks, the title and the legend are HTML elements placed over
the canvas each frame: always upright and sharp, with KaTeX for the LaTeX parts and system fonts for
Cyrillic. Alternatives: Plotly (no control over look and gestures, 3.5 MB), plain WebGL (more code for
the same result). The page draws only when something changes, which saves a phone's battery.

Turning follows the window: the camera orbits the scene's centre with z up. A cross-section uses an
orthographic camera without turning. One renderer serves all pictures of a run, chosen by tabs, because
browsers limit the number of WebGL contexts.

**D7. No build step for our own code; libraries are kept in the repository.** `web/` holds plain
HTML, CSS and JavaScript modules. three.js, KaTeX and CodeMirror 6 are bundled once by
`scripts/online_vendor.sh` (npm and esbuild, versions and a lock file in `scripts/online_vendor/`) into `web/vendor/`, which is committed with
their licences. Anyone can then change the page with only Python. Pyodide and its packages are loaded
from jsDelivr at a pinned version: they are too large for the repository. Loading them from our site
later needs only a changed address.

**D8. `scripts/online_site.py` builds the site** into `dist/online/`: `web/`, the FieldLab wheel built
from the checkout, and `site.json` with the version and each gallery program and the title from the first line of its
docstring. `--serve` serves it locally. The page's version text comes from the wheel, so page and library
cannot differ. Everything but `index.html` is in a folder named after its content, because Pages
caches for ten minutes and the files of two versions must not mix.

**D9. `symint` integrates in the same process when there are no processes.** If
`sys.platform == "emscripten"`, `integrate` calls `_integrate_here` under `sys.setprofile` with a hook that
raises when the deadline passes; the trial stopped a hard integral on time. The exception derives from
`BaseException`, since `_integrate_here` and sympy catch `Exception`. On a computer the worker process stays:
it can stop anything and does not slow sympy down. The page sets `fieldlab.settings.formula_time_limit`
to 15 s instead of 5, since the same formula takes longer there; a program can change it as usual.

**D10. Tests.** Python parts with pytest: `to_json` for every primitive and layer, a connected page
without Manim, and the in-process `symint` by choosing that path in the test. The page itself with
Playwright in headless Chromium (`tests/online/`, marker `online`, dependency group `online`, skipped
when missing): the spec's scenarios, including the five examples' output compared with the installed
library. Firefox and WebKit run in the workflow. Likeness to Manim is reviewed by eye: the tests save
pictures of the five examples next to `examples/slike/`.

**D11. Publishing.** `online.yml` runs on a push to `main` that touches `web/`, `src/`, `examples/` or the
scripts, and by hand. It builds the site, runs `tests/online/` and deploys with GitHub's Pages actions.
A failing test stops the deployment, and the old page stays.

## Risks / Trade-offs

- [A slow phone may need a minute, or run out of memory with scipy and sympy] → The editor works
  during loading, progress is shown, and the page is tried on a real phone before it is announced.
- [The time-limit hook cannot stop one long call inside C, such as huge integers] → Stop always works.
- [Pyodide moves to newer Python versions than FieldLab is tested with] → The version is pinned, and the
  browser tests run the examples on it.
- [jsDelivr is blocked or down] → The page says that loading failed (spec). Pyodide can be moved to our
  site.
- [The page and Manim drift apart when the default look changes] → Colours, sizes and texts come from
  `style.py`; the saved pictures are part of the review after a change of look.
- [The committed libraries add about 1.5 MB and need updates] → One script with pinned versions
  remakes them.

## Migration Plan

1. The user turns on GitHub Pages (Settings → Pages → Source: GitHub Actions).
2. Merge to `main`; the workflow publishes the page.
3. Try it on a phone and in Safari, and only then add the links in `README.md` and the guide.

Rollback: run the workflow on an earlier commit, or turn Pages off. The Python package is unaffected.

## Open Questions

- A nicer address, such as one on a domain of our own, can point to Pages later without other changes.
