# symbolic-results Specification

## Purpose

Lets every calculated quantity carry a number, an SI unit and, where a closed form exists, a formula
in the problem's own symbols, so students can check both the numeric and the formula answer of an
exam problem.

## Requirements

### Requirement: Named parameters
The package SHALL provide `Param(name, value)`, a named quantity that stands for a symbol in formulas
and for its value in numbers. A `Param` SHALL be usable wherever a number is accepted in source
definitions, the medium's `ε_r`, and evaluation point coordinates. Arithmetic between Params,
numbers and unit constants (for example `-a`, `2 * a`, `rho_s / 2`) SHALL produce a value that keeps
both the formula and the number. Parameter names written as Greek letter names (`rho_s`, `epsilon_r`,
`theta`) SHALL be shown as the Greek letters in formulas.

#### Scenario: Param in a source definition
- **WHEN** a user writes `a = Param("a", 5 * mm)` and places a point charge at `(-a, 0, 0)`
- **THEN** the charge is placed at x = -0.005 m
- **AND** formula results for this system use the symbol `a`

#### Scenario: Greek name
- **WHEN** a user creates `Param("rho_s", 1 * nC / m**2)` and a formula result contains it
- **THEN** the formula shows it as `ρ_s`

#### Scenario: Invalid Param name
- **WHEN** a user creates a `Param` whose name is not a valid identifier, or whose value is not a
  real number
- **THEN** an error is raised that says what a valid name and value look like

### Requirement: Free variables
The package SHALL provide `Var(name)`, a free variable with no value. A `Var` SHALL be accepted in
evaluation point coordinates. A `Var` used in a source definition or as `ε_r` SHALL raise an error
that says free variables are only supported in evaluation points.

#### Scenario: Field along an axis
- **WHEN** a user asks for `E` at `(x, 0, 0)` with `x = Var("x")`
- **THEN** the result is a formula in `x`

#### Scenario: Var in a source
- **WHEN** a user writes `PointCharge(Q, at=(x, 0, 0))` with `x = Var("x")`
- **THEN** an error is raised saying free variables are only supported in evaluation points

### Requirement: Coordinate symbols
The package SHALL provide coordinate symbols `x`, `y`, `z`, `s`, `r`, `theta` and `phi` in
`fieldlab.coords`, for writing charge densities as functions. They SHALL combine with numbers, Params
and the math helpers in the same way Params do. They SHALL be shown in formulas as `x`, `y`, `z`, `s`,
`r`, `θ` and `φ`. A coordinate symbol used anywhere other than a density (for example in an evaluation
point or a position) SHALL raise an error that says coordinate symbols are only for densities and
suggests `Var` for evaluation points.

#### Scenario: Density expression
- **WHEN** a user writes `rho0 * r / a` with `rho0` and `a` as Params and `r` from `fieldlab.coords`
- **THEN** the value can be given as a ball's `rho`

#### Scenario: Coordinate symbol in a point
- **WHEN** a user asks for `E` at `(r, 0, 0)` with `r` from `fieldlab.coords`
- **THEN** an error is raised that suggests using `Var` instead

### Requirement: Result objects
Every calculated quantity SHALL be returned as a result that carries:
- the numeric value in SI units (a float for scalars, three components for vectors),
- its SI unit (for example `V/m`, `V`, `N`),
- a formula, when one is available (see "Formula availability"),
- a short name of the quantity (for example `E`, `V`, `U`, `F`).
A scalar result SHALL convert to a float. A vector result SHALL convert to a numpy array of length 3
and SHALL expose its `x`, `y`, `z` components and its `magnitude` as scalar results.

#### Scenario: Scalar result as a number
- **WHEN** a user calls `float(s.V(at=P))`
- **THEN** the potential in volts is returned

#### Scenario: Vector components
- **WHEN** a user reads `F.y` and `F.magnitude` for a force result `F`
- **THEN** each is a scalar result in newtons

### Requirement: Result printing
Printing a result SHALL show its name, its value with 3 significant digits in scientific notation,
and its unit. Vector results SHALL print as `(x, y, z)`. A vector component whose magnitude is below
1e-9 of the vector's magnitude SHALL print as `0`. When a formula is available, printing SHALL show the
formula and the number. Results SHALL provide their formula as LaTeX.

#### Scenario: Book problem 4 force
- **WHEN** a user prints the force on Q3 in book problem 4 (chapter 1)
- **THEN** the output is `F = (0, -8.04e-11, 0) N`

#### Scenario: Formula and number
- **WHEN** a user prints `V` of a point charge `Q = Param("Q", 1 * nC)` at distance
  `r = Param("r", 1 * m)`
- **THEN** the output shows a formula equivalent to `Q/(4·π·ε₀·r)` and the value `8.99e+00 V`

#### Scenario: LaTeX export
- **WHEN** a user asks a result with a formula for its LaTeX form
- **THEN** a LaTeX string of the formula is returned

### Requirement: Formula availability
A result SHALL carry a formula when at least one `Param` or `Var` was used in the system or the
evaluation point, and every contributing source has a formula for that evaluation point. A source with
a uniform charge has a formula where its closed form is implemented. A source whose density is an
expression in coordinate symbols has a formula only where the same source with a uniform charge would
have one, and only when sympy evaluates the integral over the body within a time limit (5 seconds by
default, settable by the user). A source whose density is a Python function never has a formula. If any
contributing source has no formula there, the result SHALL carry no formula and SHALL state
"no closed form; numeric value only" when printed. When no `Param` or `Var` was used, the result SHALL
be numeric only, without that note. Wherever both exist, the formula with each `Param` replaced by its
value SHALL equal the numeric value within a relative tolerance of 1e-9.

#### Scenario: Numeric-only source
- **WHEN** a system with a Param-valued ring asks for `E` at a point off the ring's axis
- **THEN** the result has a numeric value, no formula, and prints the numeric-only note

#### Scenario: Integral that sympy cannot do in time
- **WHEN** a segment has a density expression whose field integral sympy does not finish within the
  time limit
- **THEN** the result is returned with its numeric value and the numeric-only note, within the time
  limit plus the numeric calculation time

#### Scenario: Formula and number agree
- **WHEN** any result has both a formula and a number
- **THEN** substituting the Param values into the formula gives the number within 1e-9 relative

### Requirement: Piecewise formulas
When a source's formula differs between regions (inside and outside a sphere surface or ball) and the
evaluation point contains a `Var`, the formula SHALL be piecewise, with one branch per region and the
condition of each branch shown. When the evaluation point has no `Var`, the formula SHALL be that of
the region the point lies in.

#### Scenario: Field of a ball along an axis
- **WHEN** a user asks for `E` of a uniform ball of radius `a` at `(x, 0, 0)` with `x = Var("x")`
- **THEN** the x component of the formula has one branch for `|x| ≤ a` and one for `|x| > a`

### Requirement: Results that depend on a free variable
A result that depends on a `Var` SHALL carry its formula but no single numeric value. Reading its
numeric value or converting it to a float SHALL raise an error that names the free variable and says
how to give it a value. Calling the result with a value for each free variable (for example
`result(x=2 * mm)`) SHALL return a numeric result. Passing a numpy array of values SHALL return the
values for each element. Evaluation at a value SHALL use the numeric calculation, so it works even
where the formula alone is not enough.

#### Scenario: Evaluate at a value
- **WHEN** a user calls `E(x=0.01)` on a result `E` that depends on `x`
- **THEN** a numeric result equal to `s.E(at=(0.01, 0, 0))` is returned

#### Scenario: Missing value
- **WHEN** a user calls `float(r)` on a result `r` that depends on `x`
- **THEN** an error is raised that names `x` and shows how to call `r(x=...)`
