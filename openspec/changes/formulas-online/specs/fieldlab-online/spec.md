# Spec Delta

## MODIFIED Requirements

### Requirement: Running a program
Pressing Run, or Ctrl+Enter (Cmd+Enter on a Mac) in the editor, SHALL run the program in the editor as
a script, as `python program.py` would: `__name__` SHALL be `"__main__"`, and nothing from an earlier
run, such as a variable or a changed `fieldlab.settings` value, SHALL remain. Run pressed while Python is
still loading SHALL run the program as soon as it is ready. The page SHALL stay usable while a program
runs. Output of a new run SHALL replace the output and pictures of the one before.

#### Scenario: The README's first program
- **WHEN** the student runs the README's first program
- **THEN** the output shows the result whose text is `F = (0, -8.04e-11, 0) N`, and the picture shows
  the three charges with their names, the field lines and the force on Q₃

#### Scenario: Each run starts clean
- **WHEN** a program sets `a = 1` and `fieldlab.settings.theme = "print"`, and the next one only
  prints `a`
- **THEN** the second run reports that `a` is not defined, and a view in a later run is drawn on black

#### Scenario: Same results as on a computer
- **WHEN** each of the five gallery examples is run on the page
- **THEN** its printed lines, with each typeset result read as its text, are the same as those of the
  installed FieldLab of the same version

## ADDED Requirements

### Requirement: Results as formulas
Where a program prints the text of a FieldLab result, alone or inside a longer line, the output SHALL
show the result typeset: its name, its formula if it has one, its number with a power of ten, its
unit, and the note that there is no closed form. The program SHALL NOT need any change for this, and
the string it gets from a result SHALL be the same as on a computer. Text around the result SHALL
stay as printed, in the same order.

The output SHALL show plain text instead where the program has changed the result's text, where the
formula is too long to be read as one, after the first 200 typeset results of a run, and where
typesetting fails. Where a formula and its number do not fit in one line, the number SHALL go to the
next line. What is still wider than the output SHALL scroll inside it, without making the page wider.

#### Scenario: Result in a labelled line
- **WHEN** problem 28 is run on the page
- **THEN** the line of the field at M has its label as text, followed by `E` with its components as
  fractions and the unit V/m

#### Scenario: Result without a formula
- **WHEN** the README's first program is run
- **THEN** the force is shown as `F = (0, −8.04 · 10⁻¹¹, 0) N`, with the exponent raised

#### Scenario: The program uses the text itself
- **WHEN** a program prints `len(str(V))` and then `str(V)[:5]`
- **THEN** both lines are text and the same as on a computer

#### Scenario: Results in a loop
- **WHEN** a program prints 5000 results in a loop
- **THEN** the first 200 are typeset, the others are text in the right order, and the page responds
  all the time

#### Scenario: Formula and number too wide for one line
- **WHEN** problem 9 is run and the field at M does not fit in one line of the output
- **THEN** its number is below its formula, and both are seen without scrolling

#### Scenario: Long formula on a phone
- **WHEN** a formula wider than the screen is shown on a screen 390 pixels wide
- **THEN** it can be scrolled sideways on its own, and the page cannot

### Requirement: sympy expressions as formulas
Where a program prints a sympy expression, alone, inside a longer line or as an item of a list, the
output SHALL show it typeset in the notation of results. A name or a number alone SHALL be typeset
only as an item of a list, tuple, set or dictionary. The limits, the string that the program gets and
copying SHALL be the same as for results.

#### Scenario: Solutions of an equation
- **WHEN** problem 27 is run on the page
- **THEN** the places of the strongest field are shown as a list of two fractions with a root, and
  `sqrt` is not seen in the output

#### Scenario: Copying the solutions
- **WHEN** the student copies that line
- **THEN** the clipboard has `Polje je najjače u z: [-sqrt(2)*a/2, sqrt(2)*a/2]`, as `print` gives it
  on a computer

#### Scenario: A name in ordinary text
- **WHEN** a program prints `a` from a list of solutions, and then a sentence with the word `a`
- **THEN** the sentence is text

### Requirement: Copying results
Copying from the output SHALL give each typeset result as the text that the installed FieldLab
prints, in its place among the rest of the copied text.

#### Scenario: Copying a line
- **WHEN** the student selects the line `V = …` of a typeset potential and copies it
- **THEN** the clipboard has that line as `print` gives it on a computer, for example
  `V = Q/(4·π·ε₀·r) = 8.99e+00 V`

#### Scenario: Copying part of a formula
- **WHEN** the selection begins or ends inside a formula
- **THEN** the whole text of that result is copied
