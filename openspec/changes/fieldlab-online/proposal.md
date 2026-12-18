# Proposal

## Why

Trying FieldLab today means installing it: 2 GB on the disk and 5 to 15 minutes, on a computer where
the student may install things. A web page where a student types a program, presses Run and turns the
3D picture with the mouse lets them try it in a minute, also on a phone or a school computer. A trial
on 2026-12-18 showed that FieldLab runs inside the browser and gives the same results
(`docs/backlog.md`, idea 2), so the page can be plain files: no student's program ever runs on our
computer, and nothing has to stay switched on.

## What Changes

- **A web page, FieldLab online**, at `https://zorban.github.io/fieldlab/`, open to everyone, in
  Serbian Latin. It has an editor, Run and Stop buttons, the printed results and the picture.
- **The picture is live**: in 3D it turns, moves and zooms with the mouse or fingers, as in
  `view.window()`; a cross-section moves and zooms. Buttons turn the axes, legend, names and title
  off and on.
- **Five examples to start from**: the gallery's programs, opened from a menu and run unchanged.
- **The program is kept** in the browser between visits. Nothing a student writes is sent anywhere.
- **Programs are the same as on a computer.** `view.window()` and `view.show()` put the picture on
  the page. `view.render(...)`, which needs Manim, says that files are made by the installed FieldLab.
- **In the library**: a view can be created and computed without Manim when a page shows it, and its
  geometry can be given as JSON. Formulas for non-uniform charge also work where Python cannot start
  another process. On a computer nothing changes.
- **A GitHub workflow** tests the page in a browser and publishes it from `main`.
- `README.md` and `docs/instalacija.md` link to the page at the top. Version 0.11.0.dev0.

## Non-goals

- Pictures identical to Manim's, videos, and saving pictures to a file. A server that renders with
  Manim (option B in the backlog) can be added later if students ask.
- Links that share a program, accounts, saving several programs, and a Python prompt. A link is the
  first thing to add after this version.
- Working without internet after the first visit.

## Capabilities

### New Capabilities

- `fieldlab-online`: the web page: running a program in the browser, its output and errors, the live
  picture, the examples, and privacy.

### Modified Capabilities

- `system-view`: "Drawing needs the rendering extra" no longer applies to a view that a web page
  shows.

## Impact

- New: `web/` (the page and its drawing code), `src/fieldlab/viz/online.py` (geometry as JSON and the
  connection to a page), `scripts/online_site.py` (builds and serves the site),
  `.github/workflows/online.yml`, `tests/online/`.
- Changed: `viz/view.py` and `viz/__init__.py` (the Manim check, `show`, `window`, `render`),
  `physics/electrostatics/symint.py`, `pyproject.toml`, `uv.lock`, `README.md`,
  `docs/instalacija.md`, `docs/backlog.md`.
- New dependencies, for the page only: Pyodide 314.0.8, loaded from jsDelivr, and three.js, KaTeX and
  CodeMirror, kept in the repository. The Python package gets no new dependency.
- GitHub Pages must be turned on once in the repository's settings (source: GitHub Actions).
