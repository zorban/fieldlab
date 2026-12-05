# Proposal

## Why

FieldLab exists only as an idea document (`docs/idea.md`); there is no repository, no package and no
working Python environment. Roadmap phases 0 (Setup) and 1 (Physics core) lay the base the later
phases need: visuals (phase 2) and the first gallery (phase 3) both need a package that can be
installed and imported, and a tested physics layer that calculates `E`, `V`, `U` and forces for the
basic chapter 1–2 sources. We also need early proof that Manim CE 3D rendering and Serbian Latin
LaTeX work on the target setup, before any visuals depend on them.

## What Changes

- **Repository and package skeleton**: a git repository with a `src/fieldlab` package laid out as in
  idea §6 (`physics/` with no manim import, `viz/`, `units`). `scratch/` is excluded from version
  control because the book PDFs must not be distributed.
- **Python environment**: a `uv`-managed project pinned to Python 3.13. The physics core needs only
  numpy, scipy and sympy. Manim CE is an optional `viz` extra.
- **Environment check**: `python -m fieldlab.doctor` reports whether Python, the dependencies,
  ffmpeg, LaTeX and dvisvgm are ready.
- **Manim 3D "hello world"**: `python -m fieldlab.viz.hello` renders a short 3D scene (axes, a positive
  and a negative charge, a Serbian Latin label with č, ć, š, ž, đ), so we know rendering works.
- **Installation guide** for Windows, macOS and Linux, in Serbian Latin for students.
- **Units**: SI unit and prefix constants (`pC`, `nC`, `mm`, `kV`, …), angle units (`deg`) and
  `epsilon_0`.
- **Charge sources** with one shared `E`/`V` interface: `PointCharge`, `LineSegment`,
  `InfiniteLine`, `Ring`, `Arc` (part of a ring, e.g. a semi-ring), `Disc`, `Strip` (very long),
  `SphereSurface` and `Ball`.
- **Charge given by a function**: besides a uniform charge, a body's density can be a function of
  its coordinates, for example `Q′(x)`, `ρ_s(θ)` on a sphere or `ρ(r)` in a ball. It can be written as an
  expression in coordinate symbols (`rho0 * r / a`) or as a Python function. Every finite body can
  report its total charge `Q = ∫ρ dV`, with a formula where sympy can integrate it.
- **`System`**: superposition in a uniform medium (`air`, `vacuum` or a given `ε_r`), `System.E`,
  `System.V`, `System.voltage`, `System.force_on`, and a potential reference point for systems that
  contain infinite sources.
- **Formula results**: `Param` (symbol plus value) and `Var` (free variable). Results carry a number,
  a unit and, where a closed form is implemented, a sympy formula in the problem's own symbols.
- **Tests** (pytest): every source, uniform and non-uniform, checked against an independent numeric
  Coulomb integral, `E = −∇V`, known limits (including Gauss's law for spheres and balls), and
  symbolic-vs-numeric agreement. Book problem 4 (chapter 1) is a regression test.

Out of scope (later phases): drawing anything besides the hello world scene; the other building
blocks from idea §5 (`Annulus`, `Plane`, `CylinderSurface`, `Cylinder`, `Slab`); a ball whose density
depends on direction; conductors (including metal spheres and shells), dielectric bodies, capacitance
and energy (phases 4–6); the `gauss` animation (phase 4); plots of results; forces on infinite bodies.
Spheres and balls are brought forward from phase 4 as charge sources only, because chapter 1–3
problems use them without conductors.

## Capabilities

### New Capabilities
- `project-setup`: repository, installable package, Python environment, `doctor` check, Manim 3D
  hello world, installation guide, and the rule that the physics layer never imports manim.
- `units`: SI unit and prefix constants, angle units and physical constants for writing problem input.
- `charge-sources`: the nine building blocks of this change, their shared `E`/`V` contract, uniform
  and function-defined charge densities, total charge, closed-form vs numeric evaluation, and errors
  at singular points.
- `electrostatic-system`: the `System` container: medium, superposition, `E`, `V`, `voltage`,
  `force_on`, and potential reference handling.
- `symbolic-results`: `Param`, `Var`, coordinate symbols for densities, and the result objects
  (number, unit, optional formula including piecewise formulas, printing, LaTeX, evaluation at a free
  variable).

### Modified Capabilities
<!-- None: no specs exist yet. -->

## Impact

- New code: `pyproject.toml`, `src/fieldlab/**`, `tests/**`, `docs/instalacija.md`, `README.md`,
  `.gitignore`, `.python-version`.
- New dependencies: numpy, scipy, sympy (core); manim (optional `viz` extra); pytest and ruff (dev).
- System requirements for rendering: ffmpeg, a LaTeX distribution with dvisvgm, and (where no
  wheels exist) cairo/pango build headers. These are already present on the development machine.
- New git repository in the project root; `scratch/` stays local and untracked.
