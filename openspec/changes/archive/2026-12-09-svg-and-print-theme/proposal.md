# Proposal

## Why

Professors and teaching assistants want FieldLab's pictures in their exams and problem sets. Today
`view.render(...)` writes only `.png`, `.gif` and `.mp4`. A PNG gets blurry when it is scaled in a
document, and it cannot be retouched: you cannot remove a label, move a name or change a colour. The
pictures are also drawn for a screen: white text and yellow field lines on black. A whole sheet of
black ink prints badly, and white text cannot be read on paper. Both problems have to be solved
before a picture can go on an exam sheet.

## What Changes

- **`view.render("slika.svg")`** writes a vector image (SVG) of the finished scene, the same picture
  as `.png`. Lines, arrows, surfaces and letters (LaTeX and Cyrillic too) are vector paths, so the
  file scales without blur and opens in Inkscape, Illustrator, LibreOffice and Word. It also works
  in a browser and with LaTeX (`svg` package or a PDF conversion). Letters are outlines, not
  editable text, so the file looks the same on a machine without the fonts. `quality` is accepted
  and changes only the nominal pixel size written in the file.
- **A print theme.** `System.view(theme="print")` draws on white paper: black text and names, dark
  grey axes, and field lines, equipotentials, vectors and forces in darker colours that are
  readable on white, even where the field is drawn at opacity 0.7. Positive charges stay red and
  negative charges blue. `theme="screen"` (the default) is today's look, so every picture drawn
  today is unchanged.
- `view.theme` reads and sets the theme later, as `view.text_size` does, and
  `fieldlab.settings.theme` sets the default for new views. The theme applies to every output:
  `show()`, `render(...)` (`.svg`, `.png`, `.gif`, `.mp4`), `scene_class()` and `window()`. Any
  other value raises an error that lists `"screen"` and `"print"`.
- In Jupyter an `.svg` render is shown below the cell, as a `.png` is now.
- `README.md`, `docs/instalacija.md` and the docstrings show how to make an exam picture:
  `s.view(theme="print")` and then `view.render("slika.svg")`.

## Non-goals

- SVG animation; `.svg` is a still image, like `.png`.
- Editable text in the SVG (`<text>` elements).
- A transparent background for screen-theme SVGs or for any `.png`. Only a print SVG is
  transparent, because the page it goes on is its paper.
- PDF or EPS output (any SVG editor, or `rsvg-convert`, writes those).
- A black-and-white (greyscale-only) theme. The print colours are chosen with distinct lightness
  where it matters, so a photocopy stays readable. Field lines and equipotentials are told apart by
  arrowheads and line width, as on screen.
- Changing sizes, line widths or default opacities per theme.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `system-view`: "Render to a file" accepts `.svg`; a new requirement "Theme" covers
  `theme="screen"` / `"print"`, `view.theme`, `fieldlab.settings.theme`, and that the theme holds
  for every output.
- `visual-layers`: "Default look" names the force colour for each theme, and says that the print
  theme's colours stay readable on white.

## Impact

- `src/fieldlab/viz/style.py`: the colours become two palettes, screen (today's values) and print.
- `src/fieldlab/viz/scene.py`: the builder takes its colours and background from the view's
  palette, not from module constants.
- `src/fieldlab/viz/svg.py` (new): draws the finished scene with Manim's Cairo camera onto a Cairo
  SVG surface.
- `src/fieldlab/viz/view.py`: `.svg` in `render()`, the `theme` argument and property, the
  background colour in the Manim config, and inline SVG display in Jupyter.
- `src/fieldlab/viz/window.py`: the window's background follows the theme.
- `src/fieldlab/physics/electrostatics/system.py`, `src/fieldlab/settings.py`: the `theme`
  argument and setting.
- No new runtime dependencies: `pycairo` already comes with Manim. `cairosvg` joins the dev group,
  for the test that compares an SVG with its PNG.
- Tests: `tests/viz/test_render.py`, `tests/viz/test_view_api.py`, `tests/viz/test_look.py`,
  `tests/viz/test_opengl_scene.py`. `tests/viz/cairo_baseline.json` must stay unchanged.
