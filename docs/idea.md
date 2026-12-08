# FieldLab — an electrostatics construction kit for OET1 students

> A Python library that lets a student **rebuild any exam problem from
> *Osnovi elektrotehnike 1* as a short program**: place charges, charged bodies,
> conductors and dielectrics; ask for fields, potentials, forces and capacitances;
> and see the whole system drawn and animated in 3D with Manim Community Edition.

---

## 1. Problem

OET1 (first-year course at ETF Belgrade) is almost entirely **electrostatics**. Exam problems
(*kolokvijumi*) describe a system in one paragraph and one small sketch: a few charges at given
coordinates, a charged strip above a metal plate, a spherical capacitor with two dielectric layers.
They then ask for `E`, `V`, `U`, `F`, `C` or an induced charge density.

Students usually fail on the **mental picture**, not on the algebra:

- Where does each contribution `dE` point, and which components cancel?
- What does the field look like near a grounded plane, or between two dielectrics?
- Is my answer plausible? Does the sign and the order of magnitude make sense?

Textbook figures are static and fixed: a student cannot change a parameter and watch what happens.
Ready-made animations have the same limit: they only cover the problems someone has already animated.

## 2. Main idea

Give students the **building blocks**, not finished videos.

A student who can write basic Python reads an exam problem and **describes the system in code**,
in the same terms the problem uses: coordinates, `Q`, `a`, `ρ_s`, `ε_r`. The library then:

1. **Calculates** what the problem asks for (`E`, `V`, `U`, `F`, `C`, `W`, induced and bound charges).
2. **Draws** the system in 3D: bodies, charges, field vectors, field lines, equipotentials and forces.
3. **Explains**, on request, by animating the method: superposition of `dE`, a Gaussian surface,
   image charges, refraction of field lines at a boundary.

The student can change a dimension or a charge, re-run, and *see* the effect. The library becomes a
way to check their own exam solutions and to build intuition, for **any** system they can describe,
not only the ones we prepared.

## 3. Target user

**An OET1 student** (first year, ETF Belgrade):

- Knows basic Python: variables, functions, loops. Has **not** used manim and should not need to learn it.
- Thinks in the course's terms and notation: `Q₁`, `A(a,0,0)`, `ρ_s`, `Q′`, `ε_r`, `E_kr`.
- Wants an answer to check against their own, plus a picture that makes the answer obvious.
- Works on a personal laptop, likely in VS Code or Jupyter.

**Secondary users:** teaching assistants who want to show a system during an exercise session, and us,
building the example gallery.

## 4. What using it looks like

These are **design sketches** of the target API, not a final specification. The package is called
`fieldlab`.

**Book problem 4 (chapter 1): three point charges, force on Q₃**

```python
from fieldlab import System, PointCharge
from fieldlab.units import pC, m

a = 0.2 * m
s = System(medium="air")
s.add(PointCharge(20 * pC,  at=(-a, 0, 0),    name="Q1"))
s.add(PointCharge(20 * pC,  at=( a, 0, 0),    name="Q2"))
q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * a, 0), name="Q3"))

print(s.force_on(q3))            # F = (0, -8.04e-11, 0) N

view = s.view()
view.forces(on=q3, components=True)
view.field_lines()
view.show()                      # quick preview; view.render("zadatak_004.mp4") for a video
```

**Book problem 123 (chapter 4): charged strip below a conducting plane, with a formula result**

A very long strip of width `2a`, with uniform `ρ_s`, lies parallel to a conducting plane at distance `h`.
Find the surface charge density induced in the plane.

```python
from fieldlab import System, Strip, ConductingPlane, Param, Var
from fieldlab.units import mm, nC, m

a     = Param("a", 5 * mm)                 # name for formulas, value for numbers
h     = Param("h", 10 * mm)
rho_s = Param("rho_s", 1 * nC / m**2)
x     = Var("x")                           # free variable in the answer

s = System()
s.add(ConductingPlane(y=0))
s.add(Strip(rho_s=rho_s, x=(-a, a), y=-h))   # very long along z

rho_ind = s.induced_charge_density(at=(x, 0, 0))
print(rho_ind)    # ρs_ind(x) = -ρs/π · (arctg((x+a)/h) − arctg((x−a)/h))
rho_ind.plot(x=(-5 * a, 5 * a))

view = s.view(cross_section="z=0")
view.explain("images")      # plane fades out, image strip with -ρ_s fades in
```

**Spherical capacitor with a dielectric layer**

```python
from fieldlab import System, MetalSphere, MetalShell, DielectricShell

s = System()
inner = s.add(MetalSphere(radius=a, charge=Q))
s.add(DielectricShell(r=(a, c), eps_r=4))
outer = s.add(MetalShell(radius=b, charge=-Q))

s.capacitance(inner, outer)
s.bound_charge(on="r=a")
s.view().explain("gauss", r=(0, 1.2 * b))
```

**Design principles behind these sketches**

- **Speak the course's language.** Parameters and defaults follow the book and the exam
  wording. Coordinates are given the way the exam gives them.
- **English in code, Serbian on screen.** Class, method and parameter names are in English
  (`PointCharge`, `force_on`). The words drawn on screen (titles, the legend and result panels)
  are in Serbian Cyrillic by default, for example "Сила на Q₃", "Еквипотенцијалне површи",
  "Напон U_AB"; Serbian Latin ("Sila na Q₃") is one setting away. Symbols stay in Latin and Greek
  letters in both alphabets, as in the book: charge and point names, `E`, `V`, `F`, `ρ_s`,
  formulas, axis letters and units.
- **Formulas as well as numbers.** Exam answers are formulas, so every result carries a number and,
  where a closed form exists, a formula in the problem's own symbols (`Param("a", 5 * mm)` supplies
  both the symbol and the value). When there is no closed form, the result says so and gives the
  number only.
- **Calculate without drawing.** All calculations work without rendering, so a student can check an
  answer in a second. Drawing is a separate, optional step.
- **One line per visual layer.** Field vectors, field lines, equipotentials and forces are each a
  single call with sensible defaults. Manim stays hidden but can still be reached by advanced users.
- **SI units with prefixes** (`pC`, `nC`, `mm`, `kV/cm`). Results print with units.
- **Helpful errors.** For example: "the field inside a conductor is zero; choose a point outside",
  or "this conductor setup is not supported yet; supported setups are: …".
- **Works in Jupyter and as a script.** Manim CE already supports Jupyter through `%%manim`.

## 5. Scope: building blocks

The building-block list comes from the book's seven chapters (§9) and the patterns in the solved exams.

| Group | Building blocks |
|---|---|
| **Point charges** | `PointCharge` |
| **Line charges** (`Q′`) | `LineSegment`, `InfiniteLine`, `Ring`, `Arc` |
| **Surface charges** (`ρ_s`) | `Disc`, `Annulus`, `Strip`, `Plane`, `SphereSurface`, `CylinderSurface`, with uniform or user-defined `ρ_s(θ)`, `ρ_s(x)` |
| **Volume charges** (`ρ`) | `Ball`, `Cylinder`, `Slab`, with uniform or user-defined `ρ(r)`, `ρ(x)` |
| **Conductors** | `MetalSphere`, `MetalShell`, `ConductingPlane` (method of images), `Wire`; grounded or isolated; with a given charge or potential |
| **Dielectrics** | `DielectricShell`, `DielectricSlab`, `DielectricHalfSpace`; `ε_r`, breakdown field `E_kr` |
| **Ready-made assemblies** | Plate, spherical and coaxial capacitors; two-wire line; wire above ground |

**What the library computes**

- `E` and `V` at points, along lines and on planes. `U` between two points or bodies.
- The force on a charge or body; the torque where it makes sense.
- Capacitance, stored energy, and the force from the energy method `F = −dW/dx`.
- Induced surface charge on conductors; `D`, `P` and bound charges in dielectrics.
- Total charge for a user-defined density (`Q = ∫ρ dV`).
- The maximum field and the highest voltage before breakdown.

**What the library draws**

| Concept | Visual |
|---|---|
| Charges | Red (+) and blue (−) spheres, scaled by \|Q\|; distributed charge shown as colour density on the body |
| Field `E` | Arrows on a grid or at chosen points, with length log-scaled so they stay readable near charges |
| Field lines | Lines traced from the sources; they end on negative charges or at right angles to conductors |
| Potential `V` | Equipotential contours or surfaces, a colour map, or a 3D "terrain" height surface |
| Forces | Thick arrows with optional component breakdown |
| Labels | Coordinate axes, points such as `A(a,0,0)`, dimensions, and an LaTeX result panel |
| Plots | `E(r)`, `V(x)` and similar, drawn next to the 3D scene |

**Explanation animations** (`view.explain(...)`)

| Name | Animation |
|---|---|
| `superposition` | Each source's `E` arrow appears at the point, then they add tip-to-tail into the total |
| `integration` | The body splits into `dQ` elements; their `dE` contributions add up, and symmetric components cancel |
| `gauss` | A transparent Gaussian surface grows through the body, flux arrows pass through it, and a live `E(r)` plot follows |
| `images` | The conductor fades out, the image charges fade in, and the field above stays the same |
| `boundary` | Field lines bend at a dielectric boundary; tangential and normal components of `E` and `D` are shown |
| `work` | A test charge moves along a path, accumulating `∫E·dl` |

## 6. Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│ fieldlab (public API)    System, building blocks, units         │
│   what a student imports and uses                               │
├─────────────────────────────────────────────────────────────────┤
│ viz/       Manim CE layer: View, visual layers, explain()       │
│            mapping physics objects → Mobjects, 2D/3D cameras    │
├─────────────────────────────────────────────────────────────────┤
│ physics/   numpy, scipy, sympy; no manim import                 │
│   sources  closed-form E/V where known, numeric quadrature else │
│   solvers  superposition, images, concentric/layered symmetry,  │
│            capacitance, energy, forces                          │
│   media    air/vacuum, dielectrics, conductors                  │
└─────────────────────────────────────────────────────────────────┘
examples/    gallery: book problems rebuilt with the API
```

**Key design decisions**

- **The physics layer does not depend on manim.** It can be tested on its own and is fast to use
  from the command line or notebooks.
- **One interface for every source.** Each building block implements `E(points)` and `V(points)`.
  It uses a closed form where one exists and numeric integration otherwise. Superposition is then a sum.
- **Conductors through known solutions, not a general solver.** Grounded planes use the method of
  images. Concentric spheres, coaxial cylinders and parallel plates use symmetry. Any other setup
  raises a clear "not supported yet" error instead of giving a wrong answer.
- **Cross-section view.** Many problems are effectively 2D (infinite lines, strips, coaxial
  cables), so a view can switch between full 3D and a cross-section.
- **Room for other fields later.** Electrostatics is the only field implemented now, but the code
  is organised so a magnetic field (`B`, currents) or a time-varying field can be added later
  without breaking what students already wrote. In practice: electrostatics lives in its own
  module, and the drawing layer (field vectors, field lines, colour maps) works with any vector or
  scalar field, not only `E` and `V`. No magnetic code is written until it is needed.

## 7. Examples gallery and learning path

The library is shipped together with an **`examples/` gallery**. It serves as documentation,
regression tests and a learning path at the same time:

- Each example is one book problem rebuilt with the API: short code, a printed result, and a rendered preview.
- The examples are ordered to match the course: Coulomb's law → potential → Gauss → conductors → capacitance → dielectrics → forces.
- Each example's numeric result is **tested against the book's answer**. If the physics layer breaks, the tests fail.
- The examples show students how to turn a problem statement into code, so they can then write their own.

## 8. Technology

| Concern | Choice |
|---|---|
| Language | Python |
| Rendering | **Manim Community Edition** (`manim`, the community-maintained fork of Grant Sanderson's library) |
| Numerics | numpy and scipy (quadrature, ODE integration for field lines) |
| Symbolics | sympy, for formula results wherever a closed form exists, and for LaTeX formula panels |
| Distribution | Installed from the Git repository (`pip install git+<repo-url>`). Not published on PyPI |
| Tests | pytest: building blocks against closed forms; gallery examples against the book's answers |

**Environment notes (checked 2026-12-04):** the system has Python 3.14, `ffmpeg` and LaTeX.
numpy and manim are not installed yet. Manim CE support for Python 3.14 needs checking; if it is
missing, use a virtual environment with Python 3.12 or 3.13. Students need the same setup, so a
clear installation guide (Windows, macOS, Linux) is part of the deliverable.

## 9. Source material

| Source | Location | Use |
|---|---|---|
| *Zbirka zadataka iz Osnova elektrotehnike, I deo: Elektrostatika*, Božilović, Olćan, Đorđević, ETF Beograd, 3rd ed. 2016 | `scratch/exams/zbirka_oet1_part1.pdf` | 197 pages, about 211 problems with full solutions, in Serbian Cyrillic. The main source for building blocks, gallery examples and test answers |
| Solved exams (*Rešeni kolokvijumi*) 2003–2018, I. Janevski | `scratch/exams/# [2003-2018] Rešeni KLK (OET1).pdf` | 71 pages, mostly handwritten scans. Background only: shows which problem types appear in real exams. **Not** used for gallery examples |

**Book chapters, and what each one needs from the library**

| # | Chapter | Pages | Needs |
|---|---|---|---|
| 1 | Coulomb's law and the electric field vector | 1–32 | Point charges, segments, rings, discs, strips; forces; `integration` animation |
| 2 | Potential and voltage | 33–57 | `V` and `U`; equipotentials; `work` animation; a charged particle in a uniform field |
| 3 | Gauss's law | 58–82 | Balls, cylinders and slabs with `ρ(r)` and `ρ(x)`; `gauss` animation |
| 4 | Conductors | 83–109 | Metal spheres and shells, grounding, induced charge, method of images |
| 5 | Capacitance | 110–130 | Capacitor assemblies, two-wire line, wire above ground |
| 6 | Dielectrics | 131–182 | Dielectric layers, `D`, `P`, bound charges, `boundary` animation, breakdown |
| 7 | Forces in the electrostatic field | 183–190 | Energy, `F = −dW/dx`, forces on electrodes and dielectrics |

**The most common exam problem types**, which set the MVP scope:

- Point charges at coordinates: `V` and `E` at a point.
- A charged segment or strip: `V` or `E` on an axis.
- A spherical or coaxial capacitor with dielectric layers: `C`, `U_max`, bound charges.
- A line or strip above a conducting plane: images, induced `ρ_s`.
- A boundary between two dielectrics: refraction of `E`.
- A non-uniform `ρ_s(θ)` or `ρ(r)`: total `Q`, `E(r)`.

**Copyright.** The book states that copying or republishing it without the publisher's permission is
not allowed. The gallery refers to problems by number and re-states their parameters in our own
words; it does not copy the text or figures. The PDFs stay in `scratch/` as private reference and
are not distributed.

## 10. Non-goals (for now)

- A general field solver (FEM or BEM) for arbitrary conductor shapes.
- A graphical or no-code interface. Writing Python is the intended way to use the library.
- Solving problems from their text, or producing the derivation steps. The library computes and
  shows; the student still does the derivation.
- Magnetic and time-varying electromagnetic fields (parts II–III of the book series) and circuits
  (part IV). They are not in scope now, but the name and the architecture leave room for them (§6).

## 11. Decisions

**Decided**

| Topic | Decision |
|---|---|
| Project and package name | **FieldLab**, package `fieldlab`. Chosen so the project can later grow to magnetic and electromagnetic fields |
| Rendering engine | Manim Community Edition |
| Names in code | English (`PointCharge`, `ConductingPlane`, `force_on`) |
| On-screen labels | Serbian Cyrillic by default (including ђ, ћ, љ, њ, џ, ј), Serbian Latin optional (č, ć, š, ž, đ). Symbols, formulas, names and units in Latin letters as in the book. Words are typeset with system fonts, symbols with LaTeX |
| Docstrings and error messages | English, to match the code |
| Tutorial and the gallery's explanations | Serbian Latin, to match the course; the on-screen text can be switched to Latin to match the tutorial |
| Results | Numbers always; formulas too wherever a closed form exists |
| Distribution | Installed from the Git repository; not published on PyPI |
| Gallery source | The book only. The handwritten exams are not transcribed |

No open questions remain at the idea stage.

## 12. Roadmap

| Phase | Deliverable |
|---|---|
| **0. Setup** | Repo, package skeleton, Python environment, a Manim CE 3D "hello world", installation guide |
| **1. Physics core** | Point, segment, infinite line, ring, disc and strip sources; `System.E`, `V`, `force_on`; numeric and formula results; tests against closed forms |
| **2. First visuals** | `System.view()`: charges, field vectors, field lines, equipotentials, forces, preview and render |
| **2b. Interactive window** | `view.window()`: the view in a window turned and zoomed with the mouse, with an IPython prompt next to it in a terminal, where layers can be added and removed (`view.remove(...)`, `view.clear()`), and `refresh()` |
| **2c. Default look, sizes and opacity** | A clearer default look (names and forces first, a quiet field, legend at the bottom right), `text_size` for all text, and `width=` and `opacity=` for each layer |
| **3. First gallery** | `examples/`: book problems 4, 9 (with 47), 19, 27 (with 55) and 28 from chapters 1–2 as short scripts, with an index of pictures, tested against the book's answers. **First version students can try** |
| **4. Gauss and conductors** | Volume charges, metal spheres and shells, grounded plane with images; `gauss` and `images` animations |
| **5. Capacitors and dielectrics** | Capacitor assemblies, dielectric layers, `D`/`P`/bound charge; `boundary` animation |
| **6. Forces and energy** | Energy method, forces on electrodes and dielectrics |
| **7. Student release** | Documentation, a tutorial in Serbian Latin ("Od zadatka do koda": from exam problem to code), the full gallery, feedback from real students |

**Definition of done for a building block:** it has `E` and `V` tested against a known result, it
draws correctly in 3D and in cross-section, it has a docstring with an example, and at least one
gallery problem uses it.
