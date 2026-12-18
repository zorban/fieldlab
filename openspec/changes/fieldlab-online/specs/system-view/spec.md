# Spec Delta

## MODIFIED Requirements

### Requirement: Drawing needs the rendering extra
Calling `System.view()` when Manim CE is not installed SHALL raise an error that names the
`fieldlab[viz]` install command and suggests `python -m fieldlab.doctor --viz`. Importing `fieldlab`
and doing calculations SHALL still not import manim. When a web page shows the views (capability
`fieldlab-online`), `System.view()`, its layers, `view.show()` and `view.window()` SHALL work without
Manim, and SHALL behave as that capability describes.

#### Scenario: Manim missing
- **WHEN** a user without the `viz` extra calls `s.view()`
- **THEN** an error is raised whose message contains `fieldlab[viz]`

#### Scenario: Calculations stay manim-free
- **WHEN** a program imports `fieldlab`, builds a system and calculates `E`, `V` and a force, without
  calling `view()`
- **THEN** `manim` is not among the loaded modules

#### Scenario: A view on a web page
- **WHEN** a program running on the page, where Manim does not exist, makes a view with field lines
  and calls `view.window()`
- **THEN** no error is raised and the page receives the view
