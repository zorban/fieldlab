# FieldLab

An electrostatics construction kit for students of *Osnovi elektrotehnike 1* (ETF Belgrade).

Describe an exam problem as a short Python program (point charges, charged segments, rings, discs,
strips, spheres and balls, with uniform or function-defined charge), then ask for `E`, `V`, `U`
and forces. Every result carries a number with its SI unit and, where a closed form exists, a
formula in the problem's own symbols. `System.view()` draws the system in 3D or in a
cross-section with [Manim Community Edition](https://www.manim.community/): field vectors, field
lines, equipotentials and forces, as a quick preview image or a video.

```python
from fieldlab import PointCharge, System
from fieldlab.units import m, pC

a = 0.2 * m
s = System(medium="air")
s.add(PointCharge(20 * pC, at=(-a, 0, 0), name="Q1"))
s.add(PointCharge(20 * pC, at=(a, 0, 0), name="Q2"))
q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * a, 0), name="Q3"))
print(s.force_on(q3))            # F = (0, -8.04e-11, 0) N
```

## First picture

```python
from fieldlab import PointCharge, System
from fieldlab.units import m, pC


def main():
    a = 0.2 * m
    s = System(medium="air")
    s.add(PointCharge(20 * pC, at=(-a, 0, 0), name="Q1"))
    s.add(PointCharge(20 * pC, at=(a, 0, 0), name="Q2"))
    q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * a, 0), name="Q3"))

    view = s.view()
    view.field_lines()
    view.forces(on=q3)
    view.show()                                # quick still image, opened in the image viewer
    print(view.render("zadatak_004.mp4"))      # video: charges, field lines, force, camera orbit


if __name__ == "__main__":
    main()
```

`view.show()` writes `media/fieldlab_preview.png` (in Jupyter it appears below the cell);
`view.render(...)` writes `.mp4`, `.gif` or `.png` and returns the file's absolute path. A
cross-section is `s.view(cross_section="z=0")`, where `view.equipotentials(labels=True)` and
`view.field_vectors()` are useful too.

On-screen words (legend, titles) are in **Serbian Cyrillic** by default, while names and formulas
(`Q₁`, `F`, `z = 0`) stay in Latin letters as in the textbook. For Serbian Latin, use
`s.view(alphabet="latin")`, or set it once for a whole program or notebook:

```python
import fieldlab

fieldlab.settings.alphabet = "latin"
```

## Install

Students: follow the step-by-step guide in Serbian, [docs/instalacija.md](docs/instalacija.md)
(Windows, macOS, Linux). In short, with Python 3.13, ffmpeg and LaTeX installed:

```
pip install "fieldlab[viz] @ git+https://github.com/zorban/fieldlab"
python -m fieldlab.doctor --viz      # checks Python, numpy, scipy, sympy, manim, ffmpeg, LaTeX
python -m fieldlab.viz.hello         # renders a short 3D test video
```

Already installed an earlier version? Install the `viz` extra again
(`pip install --upgrade "fieldlab[viz] @ git+https://github.com/zorban/fieldlab"`): drawing needs
the new dependency contourpy. On Linux, a sans-serif font with Cyrillic letters is needed
(`fonts-dejavu` on Debian/Ubuntu, `dejavu-sans-fonts` on Fedora).

Calculations alone need only `pip install "fieldlab @ git+https://github.com/zorban/fieldlab"`.

## Development

```
uv sync --all-extras                 # Python 3.13 venv with manim, pytest and ruff
uv run pytest                        # rendering tests are skipped if manim/LaTeX are missing
uv run ruff check
```

Raise `version` in `pyproject.toml` with every phase (0.2 is "first visuals"): `pip install
--upgrade` from Git only replaces an installed FieldLab when the version number is higher.

The idea, scope and roadmap are in [docs/idea.md](docs/idea.md). Changes are planned with
[OpenSpec](https://github.com/Fission-AI/OpenSpec) in [openspec/](openspec/).
