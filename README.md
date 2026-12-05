# FieldLab

An electrostatics construction kit for students of *Osnovi elektrotehnike 1* (ETF Belgrade).

Describe an exam problem as a short Python program (point charges, charged segments, rings, discs,
strips, spheres and balls, with uniform or function-defined charge), then ask for `E`, `V`, `U`
and forces. Every result carries a number with its SI unit and, where a closed form exists, a
formula in the problem's own symbols. Drawing the system in 3D with
[Manim Community Edition](https://www.manim.community/) comes in a later phase; for now the
rendering setup is checked by a 3D "hello world".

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

## Install

Students: follow the step-by-step guide in Serbian, [docs/instalacija.md](docs/instalacija.md)
(Windows, macOS, Linux). In short, with Python 3.13, ffmpeg and LaTeX installed:

```
pip install "fieldlab[viz] @ git+https://github.com/zorban/fieldlab"
python -m fieldlab.doctor --viz      # checks Python, numpy, scipy, sympy, manim, ffmpeg, LaTeX
python -m fieldlab.viz.hello         # renders a short 3D test video
```

Calculations alone need only `pip install "fieldlab @ git+https://github.com/zorban/fieldlab"`.

## Development

```
uv sync --all-extras                 # Python 3.13 venv with manim, pytest and ruff
uv run pytest                        # rendering tests are skipped if manim/LaTeX are missing
uv run ruff check
```

The idea, scope and roadmap are in [docs/idea.md](docs/idea.md). Changes are planned with
[OpenSpec](https://github.com/Fission-AI/OpenSpec) in [openspec/](openspec/).
