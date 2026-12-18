# FieldLab

**Rebuild an electrostatics exam problem as a short Python program, get the answer, and see the
field in 3D.**

![Three point charges, their field lines and the force on Q₃, with the camera going around them](docs/images/three_charges.gif)

**[Try it online](https://zorban.github.io/fieldlab/)** · **[Install](#install)** · **[Uputstvo na srpskom](docs/instalacija.md)** · [First program](#first-program) ·
[Examples](#examples) · [What it can do](#what-it-can-do) · [Drawing guide](docs/drawing.md) ·
[Development](#development)

For students of *Osnovi elektrotehnike 1* (ETF Belgrade) who know basic Python. You describe the
problem in its own terms (charges, rods, rings, coordinates); FieldLab calculates `E`, `V`, `U` and
forces, as numbers with units and, where a closed form exists, as formulas in the problem's own
symbols. The pictures are made with [Manim Community Edition](https://www.manim.community/), which
you don't need to know.

| [A charged rod](examples/zadatak_019.py) | [A charged ring](examples/zadatak_027.py) | [A charged semicircle](examples/zadatak_028.py) |
|---|---|---|
| ![Field lines and equipotentials of a charged rod](examples/slike/zadatak_019.png) | ![Field lines and equipotentials of a ring, in cross-section](examples/slike/zadatak_027.png) | ![Field of a semicircle in 3D](examples/slike/zadatak_028.png) |

## Install

**Without installing anything:** [FieldLab online](https://zorban.github.io/fieldlab/) runs your program in
the browser, also on a phone, and shows the results and a picture you can turn. Its texts are in
Serbian. For images and videos made with Manim, install FieldLab.

One command installs everything (uv, Python 3.13, FieldLab with Manim, IPython and TinyTeX, a small
LaTeX) and makes a project folder, `~/fieldlab-project`, with a first program and the examples. It
needs no administrator rights on Windows and macOS; on Linux it may ask for your password to
install system packages. Its messages are in Serbian for now.

Windows (PowerShell):

```
irm https://raw.githubusercontent.com/zorban/fieldlab/main/install/install.ps1 | iex
```

macOS and Linux:

```
curl -LsSf https://raw.githubusercontent.com/zorban/fieldlab/main/install/install.sh | bash
```

Then, in a new terminal:

```
cd ~/fieldlab-project
uv run my_problem.py
```

Run the command again to update. The guide in Serbian is
[docs/instalacija.md](docs/instalacija.md).

**As a zip** to hand out, which also works while this repository is private: `uv run python
scripts/student_bundle.py` writes `dist/fieldlab-install.zip` with `install.bat` (double-click) for
Windows, `install.sh` for macOS and Linux, instructions, the FieldLab wheel and pycairo for macOS.

**By hand**, with Python 3.13 and LaTeX installed:

```
pip install "fieldlab[viz] @ git+https://github.com/zorban/fieldlab"
python -m fieldlab.doctor --viz      # checks Python, numpy, scipy, sympy, manim, LaTeX
python -m fieldlab.viz.hello         # renders a short 3D test video
```

Already installed an earlier version? Install the `viz` extra again
(`pip install --upgrade "fieldlab[viz] @ git+https://github.com/zorban/fieldlab"`): drawing needs
the new dependency contourpy. On Linux, a sans-serif font with Cyrillic letters is needed
(`fonts-dejavu` on Debian/Ubuntu, `dejavu-sans-fonts` on Fedora).

Calculations alone need only `pip install "fieldlab @ git+https://github.com/zorban/fieldlab"`.

## First program

This is the program that draws the animation above:

```python
from fieldlab import PointCharge, System
from fieldlab.units import m, pC


def main():
    a = 0.2 * m
    s = System(medium="air")
    s.add(PointCharge(20 * pC, at=(-a, 0, 0), name="Q1"))
    s.add(PointCharge(20 * pC, at=(a, 0, 0), name="Q2"))
    q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * a, 0), name="Q3"))
    print(s.force_on(q3))                      # F = (0, -8.04e-11, 0) N

    view = s.view()
    view.field_lines()
    view.forces(on=q3)
    view.window()                              # a window you turn and zoom with the mouse


if __name__ == "__main__":
    main()
```

Instead of `view.window()`, `view.show()` makes a quick still image and
`view.render("zadatak_004.mp4")` a video like the one above. `view.show()` writes
`media/fieldlab_preview.png` (in Jupyter it appears below the cell); `view.render(...)` writes
`.mp4`, `.gif`, `.png` or `.svg` and returns the file's absolute path.

## Examples

[`examples/`](examples/README.md) has problems from the course's problem book rebuilt with
FieldLab, one short script each, explained in Serbian Latin: point charges (problems 4 and 9), a
charged rod (19), a ring (27) and a semicircle (28). Each prints its results, which the tests
check against the book's answers, and opens the system in the interactive window:
`python examples/zadatak_027.py`.

## What it can do

- **Charges:** points, segments, infinite lines, rings, arcs, discs, strips, spheres and balls, with
  uniform or function-defined charge.
- **Results:** `E`, `V`, `U` and forces, with SI units, and formulas where a closed form exists.
- **Pictures:** field vectors, field lines, equipotentials and forces, in 3D or in a cross-section
  such as `s.view(cross_section="z=0")`.
- **Interactive window:** turn and zoom with the mouse, and change the picture from a Python prompt
  beside it.
- **For paper too:** `theme="print"` draws on white, and `.svg` stays sharp at any size.
- **In Serbian:** on-screen words are in Cyrillic, or in Latin with `alphabet="latin"`.

The [drawing guide](docs/drawing.md) covers the window, text size, line width, themes and the rest.

## Development

The installers are in [`install/`](install/). The workflow `install` (Actions → install → Run
workflow) runs them on clean Windows, macOS and Linux machines. PyPI has no ready-made pycairo for
macOS, so ours is in `install/wheels/`; `scripts/build_pycairo_macos.sh` makes it on a Mac.

```
uv sync --all-extras                 # Python 3.13 venv with manim, pytest and ruff
uv run pytest                        # rendering tests are skipped if manim/LaTeX are missing
uv run ruff check
```

**The web page, FieldLab online**, is in [`web/`](web/): the student's program runs in their browser
with [Pyodide](https://pyodide.org/), and `fieldlab.viz.online` describes the picture that the page
draws.

```
uv run python scripts/online_site.py --serve                # build it and open http://localhost:8010
uv run --group online playwright install chromium           # once, for the tests
uv run --group online pytest tests/online                   # the page in a real browser
```

The workflow `online` tests it in Chromium, Firefox and WebKit (Safari's engine) after a push to
`main` and publishes it. `scripts/online_vendor.sh` remakes `web/vendor/` (three.js, CodeMirror and
KaTeX).

Raise `version` in `pyproject.toml` with every phase (0.2 is "first visuals"): `pip install
--upgrade` from Git only replaces an installed FieldLab when the version number is higher.

The idea, scope and roadmap are in [docs/idea.md](docs/idea.md), and ideas for
improvements, with their status, in [docs/backlog.md](docs/backlog.md). Changes are planned with
[OpenSpec](https://github.com/Fission-AI/OpenSpec) in [openspec/](openspec/).

## License

[MIT](LICENSE).
