# Drawing with FieldLab

How to change what a picture shows and how it looks, and how to use the interactive window. For a
first program, see the [README](../README.md#first-program); `s`, `q1` and `q3` below are the system
and charges of such a program.

[Cross-sections](#cross-sections) · [Language](#language) · [Text size](#text-size) · [Line width and opacity](#line-width-and-opacity) · [Removing layers](#removing-layers) · [Axes](#axes) · [Legend](#legend) · [Names](#names) · [Title](#title) · [Pictures for exams](#pictures-for-exams) · [Interactive window](#interactive-window)

## Cross-sections

`s.view(cross_section="z=0")` draws the plane z = 0 instead of the whole space.
`view.equipotentials(labels=True)`, which writes the potential on the lines, and
`view.field_vectors()` are useful there.

## Language

On-screen words (legend, titles) are in **Serbian Cyrillic** by default, while names and formulas
(`Q₁`, `F`, `z = 0`) stay in Latin letters as in the textbook. For Serbian Latin, use
`s.view(alphabet="latin")`, or set it once for a whole program or notebook:

```python
import fieldlab

fieldlab.settings.alphabet = "latin"
```

## Text size

The names of charges and forces are drawn largest, potential values and axis ticks
smallest, so the important things are read first. `s.view(text_size="large")` makes all text
1.25 times larger (for a projector), and `"small"` makes it 0.8 times as large; `"medium"` is the
default. A number from 0.5 to 3 is a factor, so `text_size=2` doubles every text. To set it for
every view a program creates:

```python
import fieldlab

fieldlab.settings.text_size = "large"
```

In the window's prompt (below), `view.text_size = "large"` followed by `refresh()` redraws the
window with larger text.

## Line width and opacity

Each layer takes `width=` and `opacity=`, so the field can stay quiet
while the force stands out:

```python
    view = s.view()
    view.field_lines(width="thin", opacity=0.5)
    view.forces(on=q3, width="thick")
    view.show()
```

`width` is `"thin"`, `"normal"` (the default) or `"thick"`, which draw lines and arrows 0.6, 1 and
1.6 times as wide, or a number from 0.25 to 4. `opacity` is a number greater than 0 and at most 1
(solid). Field lines and equipotentials are drawn at 0.7 by default, so the charges and forces
stand out; `view.field_lines(opacity=1)` draws them solid. The other layers are solid by default.
A layer's labels (potential values, force labels) take its opacity, and
its legend swatch shows its width and opacity. `view.point(...)` takes `opacity=` only.
`field_vectors`, `field_lines`, `equipotentials` and `forces` take both. Calling a layer method again
adds a second layer rather than changing the first, so `view.field_lines(width="thick")` after
`view.field_lines()` draws the lines twice.

## Removing layers

`view.remove("field_lines")` removes every layer that `field_lines` added,
and works the same for `"field_vectors"`, `"equipotentials"`, `"forces"` and `"point"`.
`view.clear()` removes all layers; the charges, axes and title stay. To replace a layer, remove it
and add it again: `view.remove("field_lines").field_lines(width="thin")`. All layers of the kind
go, so after `view.forces(on=q1)` and `view.forces(on=q2)`, `view.remove("forces")` takes both and
`view.forces(on=q1)` brings one back. `print(view)` lists the layers in the order they were added,
as the calls that made them (for example `forces(on=Q3)`). The list describes the layers; it is not
always code to paste, because sources appear by name and points given with `at=` as a count.

## Axes

`s.view(axes=False)` draws the picture without axes: no axis lines, ticks, tick values or
axis labels, in 3D and in a cross-section. Everything else, the legend and title included, stays.
`view.axes = False` turns them off later and `view.axes = True` brings them back; `view.clear()`
keeps the choice, and `print(view)` says "without axes" when they are off. In the window, the key
`a` turns them off and on.

## Legend

`s.view(legend=False)` draws the picture without its legend, and `view.legend = False`
and `view.legend = True` turn it off and on later, like the axes: `print(view)` says "without
legend", and in the window the key `l` turns it off and on. In a cross-section the plot no longer
has to make room for the legend, so it may be drawn a little larger.

## Names

`s.view(labels=False)` draws the bodies without their names, and `view.labels = False`
and `view.labels = True` turn them off and on later: `print(view)` says "without names", and in
the window the key `n` turns them off and on. Names of marked points, force labels and potential
values belong to their layers and stay.

## Title

`s.view(show_title=False)` draws the picture without its title, the one set with
`view.title(...)` or a cross-section's default one. `view.show_title = False` and
`view.show_title = True` turn it off and on later and keep its text; `print(view)` says "without
title", and in the window the key `t` turns it off and on. (The name is not `title`, because
`view.title("...")` sets the text.)

## Pictures for exams

The pictures are drawn for a screen, light on black. `s.view(theme="print")`
draws the same picture for paper: a white background, black text and names, dark grey axes, and
darker colours for the field lines, equipotentials, vectors and forces, readable on white even at
the field's default opacity. Positive charges stay red and negative ones blue. Render it to `.svg`
for an exam or a handout:

```python
    view = s.view(theme="print")
    view.field_lines()
    view.forces(on=q3)
    view.render("zadatak_004.svg")
```

An `.svg` is the same still image as `.png`, made of vector shapes, so it stays sharp at any size
in Word, LibreOffice, Inkscape or a browser (in LaTeX, with the `svg` package or after converting
it to PDF). Its parts can be moved, deleted or recoloured in a vector editor. Its letters are
outlines rather than editable text, so it looks the same on a computer without the fonts.
`quality=` changes only its nominal size. A print `.svg` has no background, so the page shows
through; a screen `.svg` keeps its black. `fieldlab.settings.theme = "print"` draws every view of
a program on white, `view.theme = "print"` changes one view later, and `theme="screen"` is the
default look.

## Interactive window

`view.window()` opens the view in a window that you can turn and zoom with the mouse, like
Manim's interactive mode. It returns when the window is closed, and it writes no file.

```python
from fieldlab import PointCharge, System
from fieldlab.units import m, pC

a = 0.2 * m
s = System(medium="air")
s.add(PointCharge(20 * pC, at=(-a, 0, 0), name="Q1"))
s.add(PointCharge(20 * pC, at=(a, 0, 0), name="Q2"))
q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * a, 0), name="Q3"))

view = s.view()
view.field_lines()
view.forces(on=q3)
view.window()
```

| | 3D view | Cross-section |
|---|---|---|
| left drag | turn the camera around the scene | move the plane |
| middle or right drag | move the scene | move the plane |
| scroll | zoom | zoom about the mouse |
| `r` | back to the starting view | back to the starting view |
| `a` | axes off and on | axes off and on |
| `l` | legend off and on | legend off and on |
| `n` | names of the bodies off and on | names of the bodies off and on |
| `t` | title off and on | title off and on |
| `q` or the close button | close the window | close the window |

The plane of a cross-section is never tilted. The title and legend stay where they are.

### The prompt

Run from a terminal (`python zadatak_004.py`), the terminal also gets an
IPython prompt while the window is open. Your variables are there (`s`, `q3`, ...) together
with `view`. For example:

```
In [1]: s.force_on(q3)
In [2]: view.equipotentials()
In [3]: refresh()      # redraw the window from the current system and view; the camera stays
In [4]: view           # list the view's layers
Out[4]:
View of 3 sources in 3D, layers:
  field_lines()
  forces(on=Q3)
  equipotentials()
In [5]: view.remove("field_lines")
In [6]: refresh()      # the window without the field lines
In [7]: view.axes = False
In [8]: refresh()      # the window without axes (the key a does the same)
In [9]: exit()         # close the window (closing the window also ends the prompt)
```

`view.theme = "print"` followed by `refresh()` shows the view on white, as it will be printed, and
`view.render("slika.svg")` in the prompt saves it.

VS Code's Run button runs the program in its terminal, so the prompt opens there too. In Jupyter
only the window opens, and the cell runs until the window is closed. `view.window(prompt=True)`
or `prompt=False` overrides this. The prompt needs IPython (`pip install ipython`; Jupyter
already includes it). Without it the window opens alone.

The window needs a desktop on the same computer and OpenGL 3.3. Over SSH, on a server or in WSL
without a desktop, `window()` raises `DisplayError`; use `view.show()` or `view.render(...)`
there.
