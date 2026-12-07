# Spec Delta

## ADDED Requirements

### Requirement: Text size
`System.view(text_size=...)` SHALL set the size of all text in the view: source and point names,
tick values, axis labels, equipotential values, force labels, the legend and the title. It SHALL
accept the words `"small"`, `"medium"` and `"large"`, which scale today's sizes by 0.8, 1 and 1.25,
or a number from 0.5 to 3, which scales them by that factor. Medium is the default look described
in the visual-layers capability. All text SHALL scale by the same factor, so names stay larger than
potential and tick values. `"medium"` SHALL be the default and SHALL draw the same picture as a view
created without the argument. `fieldlab.settings.text_size` SHALL set the
default for views created afterwards, and the view's argument SHALL take precedence over it.
`view.text_size` SHALL give the view's current factor, and assigning a word or a number to it
SHALL change the size for everything the view draws afterwards, with the same check. At
larger sizes, source names SHALL still be drawn beside their bodies rather than over them, and in
a cross-section the plot SHALL still be kept clear of the title and the legend; in a 3D view its
axes, bodies and labels SHALL be kept clear of them (field lines and vectors may pass under the
legend). Where the plot is made smaller for this, its text SHALL keep its size. The title and
legend SHALL stay inside the frame. Any other value
(another word, a number outside the range, `True` or `False`) SHALL raise an error that lists the
three words and the range. The text size SHALL apply in `show()`, `render()`, `scene_class()` and
`window()`.

#### Scenario: Larger text for a projector
- **WHEN** a user creates `s.view(text_size="large")` for book problem 4 and shows it
- **THEN** the names, tick values, legend and title are 1.25 times their medium size, and the names
  `Q₁`, `Q₂` and `Q₃` do not overlap their charges

#### Scenario: A factor
- **WHEN** a user creates `s.view(text_size=2)`
- **THEN** every piece of text is twice its medium size, also where the plot is made smaller to
  stay clear of the legend

#### Scenario: Large text in 3D
- **WHEN** a user shows book problem 4 in 3D with `text_size=2`
- **THEN** the legend in the bottom right corner covers none of the axes, charges and names; the
  plot is smaller and moved to make room for it

#### Scenario: Default from the settings
- **WHEN** a program sets `fieldlab.settings.text_size = "small"` and then creates two views, one
  with `text_size="large"`
- **THEN** the first view's text is 0.8 times its medium size and the second view's is 1.25 times

#### Scenario: Changing the size in the window
- **WHEN** a student types `view.text_size = "large"` and then `refresh()` in the prompt next to
  the window
- **THEN** the window shows the text 1.25 times its medium size, seen from the same camera angle

#### Scenario: Medium is the default
- **WHEN** a view is created with `text_size="medium"` and another one without the argument
- **THEN** both preview images are identical

#### Scenario: Wrong text size
- **WHEN** a user writes `s.view(text_size="huge")` or `s.view(text_size=10)`
- **THEN** an error is raised that lists `"small"`, `"medium"`, `"large"` and the range 0.5 to 3
