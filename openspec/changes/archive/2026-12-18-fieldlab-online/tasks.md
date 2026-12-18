# Tasks

## 1. The library without Manim

- [x] 1.1 `fieldlab.viz.online.connect()` and the connected behaviour of `View.__init__`, `show`, `window`, `render` and `scene_class` (D4); tests with Manim blocked: a connected function receives the view, `render()` names the guide, and without a connection `s.view()` still raises the `fieldlab[viz]` error
- [x] 1.2 `to_json()` (D5) for every primitive, layer kind, axes, title, legend, theme and alphabet; tests check each against `compute()`, and that the five gallery views give valid JSON without NaN
- [x] 1.3 Move drawing constants that the page needs from `viz/scene.py` to `style.py`; verify `tests/viz/test_cairo_unchanged.py` passes
- [x] 1.4 In-process integration in `symint` (D9); tests choose that path: `tests/test_symint.py` formulas agree, a hard integral returns None within 0.5 s of its limit, and the process is still used on a computer

## 2. The site

- [x] 2.1 `scripts/online_vendor.sh` and `web/vendor/` with three.js, KaTeX and CodeMirror, pinned, with licences (D7); verify that running it again changes no file
- [x] 2.2 `scripts/online_site.py` with `--serve` (D8); a test builds the site and checks the wheel, the five examples and their titles, and that every local link in `index.html` exists
- [x] 2.3 The `online` dependency group, pytest marker and Playwright fixtures that serve the built site (D10); verify one test that opens the page passes, and is skipped without Playwright

## 3. Running programs

- [x] 3.1 The worker: loading with progress, fresh runs, output in batches with the limit, cut tracebacks (D2, D3); browser tests for the README's program, clean runs, an error on line 4, a syntax error and the output limit
- [x] 3.2 The page: editor, Run, Stop, Ctrl+Enter, output, the marked error line, failed loading with a retry, all in Serbian Latin; browser tests for the endless loop, Run during loading, and a blocked download
- [x] 3.3 Examples menu, the kept program and getting it back; browser tests for opening problem 27, reloading the page, and undoing an opened example
- [x] 3.4 The layout on a phone; a browser test at 390 pixels finds no sideways scrolling
- [x] 3.5 A browser test that the five examples print the same lines as the installed FieldLab, and that a run sends no request

## 4. The picture

- [x] 4.1 Bodies, axes, field lines, vectors, equipotentials, forces and points in 3D with three.js (D6); browser tests that the picture is not blank and no error is logged for every primitive and layer
- [x] 4.2 Labels, ticks, title and legend as HTML with KaTeX, in both alphabets, text sizes and themes; browser tests check the legend's and title's text for the five examples and a `print`, `latin` view
- [x] 4.3 Cross-sections with the orthographic camera; a browser test that dragging moves and never tilts the plane
- [x] 4.4 Mouse, touch, buttons and keys, and tabs for several pictures; browser tests for turning and returning, each switch, two views, and typing `a` in the editor
- [x] 4.5 Save pictures of the five examples beside `examples/slike/` and compare them by eye; fix what differs and note the result here
  - Result: bodies, lines, arrows, axes, names and texts are in the same places. Fixed: the field-strength swatch ran from weak to strong. Left as they are: the legend's letters are a little larger so they stay readable, a marked point in 3D is a small ball instead of a flat disc, and a few tick values near names are shown that Manim leaves out, or the reverse.

## 5. Publishing

- [x] 5.1 `.github/workflows/online.yml` (D11), with Chromium, Firefox and WebKit; verify a run by hand builds and passes its tests
- [x] 5.2 The user turns on GitHub Pages; verify `https://zorban.github.io/fieldlab/` runs the first program
- [x] 5.3 The user tries the page on a phone; note the model, the loading time and any problem here
  - Result (2026-12-18): the user tried it on a phone and everything works. The model and the loading time were not noted.
- [x] 5.4 Links in `README.md` and `docs/instalacija.md`, the README's development section (building and serving the site), `docs/backlog.md` (idea 2 done, the share link as a new idea) and version 0.11.0.dev0 in `pyproject.toml` and `uv.lock`; verify the links open and `uv lock --check` passes

## 6. Final check

- [x] 6.1 `uv run pytest`, `uv run pytest -m slow`, `uv run pytest tests/online`, `uv run ruff check` and `openspec validate fieldlab-online --strict` all pass
