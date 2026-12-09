# Spec Delta

## MODIFIED Requirements

### Requirement: Render to a file
`view.render(path)` SHALL write the view to `path` and return the absolute path of the written file.
The file type SHALL follow the suffix: `.mp4` and `.gif` SHALL be animations, and `.png` and `.svg`
SHALL be still images of the finished scene. An `.svg` file SHALL show the same picture as a `.png`
of the same view and quality, drawn as vector shapes: its lines, arrows, surfaces and letters SHALL
be vector paths, with no embedded bitmap, so that the picture scales without blur and its parts can
be selected, moved and recoloured in a vector editor. Its letters SHALL be outlines, so it SHALL look
the same on a computer without the fonts used to draw it. In the screen theme its background SHALL
be the theme's background colour (black); in the print theme it SHALL have no background, so that
the page it is placed on shows through. In an animation, the bodies SHALL appear first, then each layer in the order its
method was called, then, in a 3D view, the camera SHALL orbit once around the scene. A `quality`
argument SHALL accept `"low"`, `"medium"` and `"high"`, with `"medium"` as the default; for `.svg`
it SHALL set only the picture's nominal size in pixels. An existing file at `path` SHALL be
overwritten. Any other suffix or quality SHALL raise an error that lists the accepted values,
before any rendering starts. In Jupyter the rendered file SHALL also be displayed inline, `.svg`
included.

#### Scenario: Video of book problem 4
- **WHEN** a user calls `view.render("zadatak_004.mp4")`
- **THEN** a video file `zadatak_004.mp4` is written in the current directory and its absolute path
  is returned

#### Scenario: Still image
- **WHEN** a user calls `view.render("slika.png", quality="high")`
- **THEN** a PNG image of the finished scene is written

#### Scenario: Vector image for an exam
- **WHEN** a user draws book problem 4 in 3D with `field_lines()` and `forces(on=q3)` and calls
  `view.render("zadatak_004.svg")`
- **THEN** an SVG file is written whose picture, turned into pixels at the same size (on white,
  for a print SVG), matches `view.render("zadatak_004.png")` (the same shapes in the same colours
  and places), and the file contains vector paths and no embedded image

#### Scenario: A cross-section as SVG
- **WHEN** a user renders the dipole cross-section with field lines and labelled equipotentials to
  `slika.svg`
- **THEN** the SVG shows the same picture as the `.png`, with Cyrillic legend text and LaTeX names
  drawn as paths

#### Scenario: Unknown format
- **WHEN** a user calls `view.render("video.avi")`
- **THEN** an error is raised that lists `.mp4`, `.gif`, `.png` and `.svg`

## ADDED Requirements

### Requirement: Theme
`System.view(theme=...)` SHALL choose the colours a view is drawn in. `"screen"`, the default, SHALL
be the look described in the visual-layers capability: light text and lines on black, and SHALL
draw the same picture as a view created without the argument. `"print"` SHALL draw for paper: a
white background, black text, names and point markers, dark grey axes, and field lines,
equipotentials, field vectors and forces in colours that are readable on white. Each of these
colours, at the opacity it is drawn with by default, SHALL have a contrast ratio of at least 3:1
against white. Positive, negative and zero charge SHALL keep their colours (red, blue and grey) in
both themes. Sizes, line widths, opacities, positions and texts SHALL be the same in both themes;
only colours SHALL differ. `fieldlab.settings.theme` SHALL set the default for views created
afterwards, and the view's argument SHALL take precedence over it. `view.theme` SHALL give the
view's current theme, and assigning `"screen"` or `"print"` to it SHALL change the colours of
everything the view draws afterwards. Any other value SHALL raise an error that lists `"screen"`
and `"print"`, and SHALL leave the view unchanged. The theme SHALL apply in `show()`, `render()`
(every file type), `scene_class()` and `window()`.

#### Scenario: An exam picture
- **WHEN** a user draws book problem 4 with `s.view(theme="print")`, adds `field_lines()` and
  `forces(on=q3)`, and calls `view.render("zadatak_004.svg")`
- **THEN** the SVG has no background, so it sits on the white page; the title, names, legend text
  and tick values are black, Q₁ and Q₂ are red and Q₃ is blue, and the field lines and force arrow
  are clearly visible on white

#### Scenario: Screen is the default
- **WHEN** a view is created with `theme="screen"` and another one without the argument
- **THEN** both preview images are identical, and identical to the preview drawn before this change

#### Scenario: Default from the settings
- **WHEN** a program sets `fieldlab.settings.theme = "print"` and then creates two views, one with
  `theme="screen"`
- **THEN** the first view is drawn on white and the second on black

#### Scenario: Changing the theme in the window
- **WHEN** a student types `view.theme = "print"` and then `refresh()` in the prompt next to the
  window
- **THEN** the window shows the view on white, seen from the same camera angle

#### Scenario: Wrong theme
- **WHEN** a user writes `s.view(theme="dark")` or sets `view.theme = None`
- **THEN** an error is raised that lists `"screen"` and `"print"`, and the view's theme is unchanged
