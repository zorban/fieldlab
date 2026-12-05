# Design

## Context

The project root has only `docs/idea.md`, `scratch/` (private PDFs and notes) and `openspec/`. It is
not a git repository yet. See proposal.md for motivation and the specs for the required behavior.

Environment facts checked on 2026-12-04 that shape the setup:

- The machine has Python 3.14 (system), 3.13 (pyenv) and 3.12, plus `uv` 0.8.3, ffmpeg, TeX Live
  (with `standalone`) and the cairo/pango development headers.
- Manim CE 0.22.1 declares support for Python 3.11–3.14. Its compiled dependencies differ by platform:
  - `manimpango` 0.7.1 has wheels for cp312/cp313 on Windows and macOS, and none for cp314.
  - `pycairo` 1.29.2 has wheels for cp312/cp313 on Windows only.
  - On Linux both are built from source for every Python version, and on macOS pycairo is too.
- numpy, scipy and moderngl have cp314 wheels; sympy is pure Python.

## Goals / Non-Goals

**Goals:**
- A layout that already separates `physics/` (no manim) from `viz/`, and keeps electrostatics in its
  own subpackage so magnetic fields can be added later without moving code (idea §6).
- One small source contract that later sources (annulus, volume charges, images) can implement.
- A numeric path that is fast and vectorised (phase 2 will evaluate fields on grids), and a separate
  symbolic path that only runs when Params or Vars are used.

**Non-Goals:**
- Performance tuning for dense visual grids (disc off-axis is per-point quadrature for now).
- Dimensional checking of user input.
- CI configuration: there is no remote repository yet.

## Decisions

### D1. Python 3.13, managed with uv; manim as an optional extra
`.python-version` pins 3.13 and `requires-python = ">=3.12"`. The build backend is hatchling.
Core dependencies are numpy, scipy and sympy. `manim` goes in the optional extra `viz`, and pytest
and ruff go in a `dev` dependency group. `uv sync --all-extras` sets up the development environment.

*Why:* 3.13 is the newest version for which Windows students get prebuilt manimpango and pycairo
wheels. 3.14 would make every Windows student compile C code. Keeping manim optional means
`pip install fieldlab` works for calculation-only use even where cairo or pango cannot be built.
*Alternatives:* 3.14 (rejected because of the wheels); conda (heavier and less familiar to students;
we can mention it in the guide later if pip installs fail too often); poetry (uv is already installed
and faster).

### D2. Package layout
```
src/fieldlab/
  __init__.py            # public API re-exports: System, sources, Param, Var
  units.py               # unit constants, epsilon_0, e
  errors.py              # FieldLabError hierarchy
  symbolic.py            # Param, Var, SymValue, math helpers (sqrt, sin, cos, atan, pi)
  coords.py              # coordinate symbols x, y, z, s, r, theta, phi (for densities)
  settings.py            # formula_time_limit and similar user settings
  results.py             # ScalarResult, VectorResult, printing and LaTeX
  doctor.py              # python -m fieldlab.doctor
  physics/
    media.py             # Medium (eps_r → ε, symbolic ε)
    geometry.py          # point normalisation, local frames, distance helpers
    electrostatics/
      system.py          # System
      sources/base.py    # Source contract
      sources/{point,segment,line,ring,arc,disc,strip,sphere,ball}.py
      density.py         # Density: uniform | expression | callable; integration helpers
      symint.py          # time-limited symbolic integration (D17)
  viz/
    __init__.py          # imports manim lazily; clear error if missing
    tex.py               # TexTemplate for Serbian Latin
    hello.py             # python -m fieldlab.viz.hello
tests/ (physics/, viz/, reference.py)
docs/instalacija.md, README.md
```
`fieldlab/__init__.py` never imports `fieldlab.viz`. A test runs a subprocess that imports fieldlab,
does calculations and asserts that `manim` is not in `sys.modules`.

### D3. Units are plain SI floats
`units.py` defines module-level floats (`pC = 1e-12`, `mm = 1e-3`, `μC = uC`). Results know their
own unit from the quantity type (E → `V/m`, F → `N`).
*Why:* It is the simplest form for students, it works unchanged with numpy arrays and with sympy, and
it matches the course, where everything is converted to SI anyway.
*Alternatives:* pint or astropy quantities would add dimensional checking, but they make sympy
interaction, numpy vectorisation and student error messages much harder. We can revisit this if
unit mistakes turn out to be common.

### D4. Param / Var as our own wrapper over sympy
`SymValue` holds a sympy expression and a dict `{Symbol: float}` of the Params it contains, and
defines the arithmetic operators (with the reflected forms), `__neg__`, `__pow__` and `__float__`.
`Param(name, value)` is a `SymValue` whose expression is a new `Symbol(name)`. `Var(name)` is a
`SymValue` with no value. The math helpers (`sqrt`, `sin`, `cos`, `atan`, `pi`) accept floats or
SymValues.
- Assumptions: a Param's symbol is created `positive=True` when its value is positive, `negative=True`
  when negative, and `real=True` otherwise, so that sympy can simplify `√(a²)` to `a`. A Var is only
  `real=True`.
- Two Params with the same name but different values in one system raise an error. Using the same
  Param object again is fine.
- Every user input goes through `as_input(x) -> (value: float | None, expr: sympy.Expr, params)`.
  Plain ints stay `Integer`, other floats become `Float`. Angle inputs are also passed through
  `nsimplify(value, [pi])` with a 1e-12 tolerance, so `180 * deg` becomes exactly `π` in formulas and
  `sin(π)` is 0 rather than 1.2e-16.
- A third kind, `Coord`, is a `SymValue` whose expression is one of the fixed coordinate symbols in
  `coords.py`. `as_input` rejects `Coord` (and `Var`) wherever only a value is allowed. Density
  arguments go through `as_density` instead (D15).

*Why not subclass `sympy.Symbol`?* sympy caches symbols by name and assumptions, so
`Param("a", 1)` and `Param("a", 2)` would become the same object. A wrapper avoids that and keeps
sympy out of the user-facing type.

### D5. Source contract: numeric path plus optional symbolic path
```
class Source:
    name: str | None
    infinite: bool
    size: float                                   # used by the singular-point tolerance
    def E_num(P: (N,3), eps: float) -> (N,3)
    def V_num(P: (N,3), eps: float) -> (N,)       # infinite sources: fixed arbitrary gauge
    def distance(P) -> (N,)                       # distance to the charged set
    def E_sym(p: Matrix3, eps: Expr) -> Matrix | None   # None = no closed form at p
    def V_sym(p: Matrix3, eps: Expr) -> Expr | None
    def charge_elements(n) -> (points, dq)        # finite bodies; used for forces
    def total_charge() -> ScalarResult            # finite bodies
```
Each source stores its charge as a `Density` object (D15). Uniform sources use their closed forms.
Non-uniform sources use the integration scheme in D16 for numbers and D17 for formulas.
`System` passes `eps = ε_r·ε₀`. Infinite sources return a potential with an arbitrary fixed constant
(for example `−Q′/(2πε)·ln(ρ / 1 m)`). `System.V` always returns `V(P) − V(ref)` when a reference is
set, so the constant cancels. `voltage` is `V(A) − V(B)` with no reference needed. Requesting `V` with
an infinite source and no reference raises `ReferenceRequiredError`.

The numeric value of every result comes from the numeric path. The formula comes from the symbolic
path and is never used to compute numbers. Tests check that the two agree.

### D6. Closed forms and numerics per source
| Source | E / V numeric | Formula |
|---|---|---|
| PointCharge | Coulomb | everywhere |
| LineSegment | closed form in the segment's local frame: E∥ = k·Q′(1/R_B − 1/R_A), E⊥ from `s/R` terms, `V = k·Q′·ln((R_A+R_B+L)/(R_A+R_B−L))` | everywhere off the segment |
| InfiniteLine | `Q′/(2πε)·ρ̂/ρ` | everywhere off the line |
| Ring | on axis: closed form; off axis: complete elliptic integrals `K`, `E` (`scipy.special.ellipk/ellipe`) in cylindrical coordinates | on axis only |
| Arc | on axis: closed form (axial part as a ring of charge `Q′·a·Δφ`, in-plane part `∝ (sin φ₂ − sin φ₁, cos φ₁ − cos φ₂)`); off axis: `quad` over `phi` of the point-charge kernel | on axis only |
| Disc | on axis: closed form; off axis: `scipy.integrate.quad` over radius of ring contributions, with a breakpoint at the point's radial coordinate | on axis only |
| SphereSurface | uniform: shell theorem; `rho_s(theta)`: `quad` over `theta` of ring contributions (elliptic kernel); `rho_s(theta, phi)`: `dblquad` | uniform only, piecewise inside/outside |
| Ball | Gauss: `Q_enc(r)` (closed for uniform, `quad` for `rho(r)`), `V(r) = ∫_r^∞ E dr` split at `a` | uniform; `rho(r)` via D17; piecewise |
| Strip | 2D closed form in the strip frame (width `u`, normal `w`): `E_u = ρ_s/(4πε)·ln(((u−u₁)²+w²)/((u−u₂)²+w²))`, `E_w = ρ_s/(2πε)·(atan((u₂−u)/w) − atan((u₁−u)/w))` (0 for w = 0 outside the strip), `V` from the closed integral of `ln` | everywhere off the strip |

Numerically sensitive forms (`1 − s/R` near the segment's line, `R_A + R_B − L` near the extension,
the elliptic parameter close to 1 near the ring) are rewritten in cancellation-free form, for example
`R − s = d²/(R + s)`. "On axis" for formulas is decided symbolically: the point's component
perpendicular to the axis must simplify to 0.

### D7. Symbolic assembly and display
`System` builds the evaluation point as a sympy 3-vector, sums the sources' `E_sym`/`V_sym`, and then
simplifies. Expressions with `count_ops ≤ 300` get `sympy.simplify`; larger ones are left as they are, so
simplification cannot hang. (`together` + `cancel`, the first plan for large ones, took about 9 s on
a sum of 60 fractions and made the formula longer.) Formulas are printed with a custom printer that writes
`atan` as `arctg`, `log` as `ln` and `epsilon_0` as `ε₀`, matching the book's notation. The LaTeX
printer uses the same mapping (`\operatorname{arctg}`). `ε₀` is a symbol in formulas. A numeric `ε_r`
appears as its number, and a Param `ε_r` as its symbol.

### D8. Results
`ScalarResult` and `VectorResult` hold `name`, `unit`, `value` (float or array, or `None` when the
result depends on a Var), `formula` (sympy or `None`), `numeric_only_note: bool`, and an `evaluator`
closure. Calling `result(x=...)` substitutes the Var values into the point coordinates (lambdified),
then calls the numeric path. With array inputs this is one vectorised call. The `__str__` method
follows the printing rules in the symbolic-results spec. `__float__`, `__array__`, `.x/.y/.z` and
`.magnitude` are provided. `magnitude` keeps a formula when the vector has one.

### D9. Forces
`force_on(point_charge)` is `Q·E_others(at)`, using both paths. `force_on(finite body)` sums
`dq·E_others` over the body's `charge_elements`. Segments use Gauss–Legendre nodes. Rings use the
trapezoidal rule in angle, which converges very fast for periodic integrands. Arcs use Gauss–Legendre
in angle, because the integrand is not periodic over a part of a circle. Discs use Gauss–Legendre in
radius and the trapezoidal rule in angle. Sphere surfaces use Gauss–Legendre in `cos θ` and the
trapezoidal rule in `φ`. Balls use Gauss–Legendre in `r` and `cos θ` and the trapezoidal rule in `φ`.
A non-uniform density multiplies each node's weight (D15). The node count doubles until the relative change is below
1e-8. Infinite bodies raise `NotSupportedError`. The same `charge_elements` will later drive the
`integration` animation.

### D10. Errors
`FieldLabError` is the base class. `SingularPointError(FieldLabError, ValueError)`,
`ReferenceRequiredError(FieldLabError, ValueError)`, `NotSupportedError(FieldLabError,
NotImplementedError)` and `InvalidInputError(FieldLabError, ValueError)` derive from it. Messages are
in English (idea §11), say what was wrong, and say what to do instead. Subclassing the built-ins lets
generic `except ValueError` code keep working.

### D11. Rendering setup
`viz/tex.py` builds a Manim `TexTemplate` that adds `\usepackage[T1]{fontenc}` and `lmodern`, so
č, ć, š, ž and đ typeset correctly in both text and math labels. Phase 2 reuses it. `hello.py` builds a
`ThreeDScene` (axes, a red and a blue sphere, a fixed-in-frame `Tex` label, a slow camera orbit),
renders it under `tempconfig(quality="low_quality")`, and prints the movie path. Output goes to
manim's default `media/`, which is git-ignored. `viz/__init__.py` turns an `ImportError` for manim into
a message that names `pip install "fieldlab[viz] @ git+…"`.

### D12. Doctor
It uses `importlib.metadata` for package versions and `shutil.which` for `ffmpeg`, `latex` and
`dvisvgm`. Each line has the form `[OK]`/`[MISSING]`/`[WARN] item — version or hint`. The exit codes
follow the project-setup spec.

### D13. Tests
- `tests/reference.py`: an independent Coulomb integral for each source shape using
  `scipy.integrate.quad`/`dblquad`/`tplquad` directly on the charge density, written as a plain
  Python function, in Cartesian or spherical coordinates. For the ball it does the full 3D volume
  integral, so the Gauss shortcut is checked independently. It shares no code with `fieldlab`.
- Non-uniform cases: at least one density per body that has a known closed result (segment `Q′ ∝ x`,
  sphere `ρ_s ∝ cos θ` with its uniform internal field, ball `ρ ∝ r`), plus one arbitrary density per
  body checked only against the reference.
- For each source: compare with the reference at seeded random points (excluding points within 1e-3
  of the body's size); check `E ≈ −∇V` with central differences; check the spec's closed-form
  scenarios and limits; check symbolic vs numeric agreement for the Param case.
- The system: superposition, medium scaling, reference handling, voltage antisymmetry, Newton's third
  law, and book problem 4 (chapter 1).
- `viz` tests are marked `viz` and skipped when manim or LaTeX is missing. They compile the Serbian
  template and render the hello scene at the lowest quality.

### D14. Repository hygiene
`git init` with a `.gitignore` for `scratch/`, `media/`, `.venv/`, `__pycache__/`, `*.egg-info`,
`.pytest_cache/` and `.ruff_cache/`. `docs/idea.md` and `openspec/` are tracked. The installation
guide is in Serbian Latin (`docs/instalacija.md`) because students read it (idea §11). README.md is a
short English overview that links to it.

### D15. Densities: one `Density` type, three forms
`as_density(value, allowed_coords)` returns `Density(kind, expr, func, params)`:
- **uniform**: a number or Param (no coordinate symbols in the expression);
- **expression**: a `SymValue` that contains `Coord`s. It is checked against the body's allowed
  coordinates (the table in the charge-sources spec), then lambdified to a numpy function for the
  numeric path, and kept as sympy for D17;
- **callable**: a Python function. Its parameter names are read with `inspect.signature` and checked
  against the allowed coordinates. It is wrapped with `np.vectorize` if calling it with an array fails.
Each body maps its own parametrisation (for example `phi` on an arc, or `s` on a segment) to the
coordinates the density uses. Global `x, y, z` are computed from the parametrisation, so a density can
mix them.

*Why coordinate symbols instead of only lambdas:* exam answers for non-uniform charges are formulas
(`Q = π·ρ0·a³`), and only an expression can be integrated symbolically. Lambdas stay for densities that
students find easier to write as code.

### D16. Numeric integration for non-uniform densities
A body's field is the integral of the Coulomb kernel weighted by the density over the body's
parametrisation. To keep the integrals low-dimensional, each body uses the cheapest exact reduction:
- segment: 1D `quad_vec` over `s`; strip: 1D `quad_vec` across the width of the 2D line-charge kernel;
- ring and arc: 1D `quad_vec` over `phi`;
- disc: if the density depends only on `r`, 1D `quad` over rings (the uniform disc's own method);
  otherwise `dblquad` over `r, phi`;
- sphere surface: if the density depends only on `theta`, 1D `quad` over rings; otherwise `dblquad`;
- ball: Gauss with a 1D `quad` for `Q_enc(r)`, so no volume integral is needed.
Breakpoints are passed where the kernel peaks (the point's projection onto the body). Tolerances are
`epsrel = 1e-10`, so the 1e-6 spec bound holds with margin. `charge_elements` uses the same
parametrisations with the density as weights, so forces (D9) work unchanged.

### D17. Time-limited symbolic integration
`symint.integrate(expr, *limits, timeout)` runs `sympy.integrate` in a worker process (a
`concurrent.futures.ProcessPoolExecutor` with one worker that is created when first needed and reused).
If the result is not back within `settings.formula_time_limit` (5 s), the worker is terminated and
replaced, and `None` is returned. A result that still contains an unevaluated `Integral` also counts as
`None`. Results are cached by `(srepr(expr), limits)`, so repeated calls in a notebook are immediate.
It is used for `total_charge`, `Q_enc(r)`, the on-axis integrals of non-uniform rings, arcs and discs,
and the integrals of non-uniform segments and strips.
*Why a process:* sympy cannot be interrupted from a thread, and `signal.alarm` does not exist on
Windows. *Alternative:* `manual=True` integration only. It is faster, but it misses many integrals that
students meet (`arctg` and `ln` forms), so it is tried first inside the worker, before the full
`integrate`.

### D18. Arc, sphere and ball formulas
- Angles follow the spec rule. `geometry.py` builds the frame `(e_0, e_90, n)` from `normal` and
  `zero_direction`, and every ring-like body uses it.
- Piecewise formulas use `sympy.Piecewise` with the conditions written in terms of the distance from
  the centre (`r ≤ a`), where `r` is the distance from the centre written in the evaluation point's
  symbols. Without a Var, the region is chosen from the point's numeric value and only that branch is
  returned.
- An arc over a full 2π delegates to the ring formulas, so the two give identical numbers.

## Risks / Trade-offs

- [No wheels for pycairo on Linux/macOS, or for manimpango on Linux] → The guide lists the system
  packages per OS (`libcairo2-dev libpango1.0-dev pkg-config python3-dev` on Debian/Ubuntu,
  `brew install cairo pango pkg-config` on macOS). The doctor points to them. Calculations still work
  without `viz`.
- [Windows students on Python 3.14 get build failures] → The guide says to install 3.13 explicitly
  (`py -3.13` / `uv python install 3.13`), and doctor warns on 3.14 when manim is missing.
- [sympy simplification is slow or gives ugly forms for multi-source systems] → Simplification is
  capped by size (D7). The formula is only for display, and numbers never depend on it.
- [sympy integration hangs or returns huge expressions] → Time limit and worker process (D17); the
  same size-capped simplification as D7; numbers never wait for or depend on formulas.
- [Starting the worker process is slow on Windows (about 1 s for spawn and the sympy import) and needs
  an importable `__main__` in scripts] → The worker is started only when a formula with a non-uniform
  density is needed. The scripts in the guide use `if __name__ == "__main__":`, and Jupyter works as
  is. If the worker cannot start, the result falls back to numeric only with the usual note.
- [Non-uniform 2D integrals (`dblquad`) are slow] → Used only for densities that depend on two angles,
  which are rare in the book. Phase 2 grids may need a fixed-order rule.
- [Disc off-axis quadrature is slow on large grids] → Acceptable for phase 1 (single points). Phase 2
  can switch to vectorised fixed-order Gauss–Legendre with the same contract.
- [Plain-float units allow dimensionally wrong input] → The result units make mistakes visible, and
  the gallery shows the correct pattern. Revisit if needed (D3).
- [Param sign assumptions make a formula valid only for that sign] → The formula is always shown
  with its Params' values, and the numeric path does not use it. This is documented in the `Param`
  docstring.
- [LaTeX packages missing on student machines (MiKTeX installs on demand)] → The guide tells MiKTeX
  users to allow automatic package installs. The hello scene is the smoke test.

## Migration Plan

Greenfield: nothing to migrate. The rollback is to delete the generated files. `scratch/` is never
touched.

## Open Questions

- Should the student guide also offer a conda-based path for machines where pip cannot build
  cairo/pango? We can decide after the first students try the pip path. It does not change these specs.
