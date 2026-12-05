# electrostatic-system Specification

## Purpose

Provides `System`, the container a student fills with charge sources to rebuild an exam problem, and
the calculations they ask of it: field, potential, voltage and force, found by superposition in a
uniform medium.

## Requirements

### Requirement: System and medium
A user SHALL create a system with `System(medium=...)`. The medium SHALL be `"air"` (the default) or
`"vacuum"`, both with `ε_r = 1`, or a relative permittivity given as a number or a `Param` through
`System(eps_r=...)`. The whole space SHALL be filled with this one medium. An unknown medium name, a
non-positive `ε_r`, or giving both `medium` and `eps_r` SHALL raise an error that lists the accepted
forms.

#### Scenario: Default medium
- **WHEN** a user creates `System()`
- **THEN** the system uses `ε_r = 1`

#### Scenario: Dielectric medium
- **WHEN** a user creates `System(eps_r=4)` and adds a point charge
- **THEN** `E` and `V` are one quarter of their values in `System()`

#### Scenario: Unknown medium
- **WHEN** a user creates `System(medium="water")`
- **THEN** an error is raised that lists `"air"`, `"vacuum"` and `eps_r=...` as accepted forms

### Requirement: Adding sources
`System.add(source)` SHALL add a charge source and return the same source, so it can be kept for
later calls such as `force_on`. A source MAY have a `name`; names within one system SHALL be unique.
Sources without a name SHALL be named automatically by kind and order, for example `Q1`, `Q2` for point
charges. Adding the same source object twice, or a name already in use, SHALL raise an error.

#### Scenario: Keep a handle
- **WHEN** a user writes `q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * a, 0), name="Q3"))`
- **THEN** `q3` is the point charge that was added

#### Scenario: Duplicate name
- **WHEN** a user adds two sources named `"Q1"`
- **THEN** an error is raised that names `"Q1"`

### Requirement: Electric field
`System.E(at)` SHALL return the electric field at a point as the vector sum of the fields of all
sources, as a vector result in V/m. Given an N×3 array of points, it SHALL return an N×3 numpy array.
The error rules of each source at singular points SHALL apply.

#### Scenario: Superposition
- **WHEN** a system has two point charges and `E` is asked at a point
- **THEN** the result equals the sum of the two charges' fields at that point

#### Scenario: Empty system
- **WHEN** `E` is asked in a system with no sources
- **THEN** the zero vector is returned

### Requirement: Potential
`System.V(at)` SHALL return the potential at a point as the sum of the sources' potentials, as a
scalar result in volts. When every source is finite, the potential SHALL be zero at infinity. When any
source is infinite, the potential SHALL be taken relative to a reference point given by
`System(reference=(x, y, z))` or by `V(at, reference=(x, y, z))`; the argument SHALL take precedence.
Without a reference point in that case, `V` SHALL raise the error described for infinite sources.

#### Scenario: Finite sources
- **WHEN** `V` is asked in a system of point charges with no reference point
- **THEN** the potential with zero at infinity is returned

#### Scenario: Infinite source without reference
- **WHEN** `V` is asked in a system that contains a strip and no reference point
- **THEN** an error is raised that suggests `System(reference=...)` or `System.voltage(A, B)`

#### Scenario: Reference point
- **WHEN** `V` is asked at the reference point itself
- **THEN** 0 is returned

### Requirement: Voltage between two points
`System.voltage(A, B)` SHALL return `U_AB = V(A) − V(B)` as a scalar result in volts. It SHALL work in
every system, including systems with infinite sources and no reference point.

#### Scenario: Voltage near an infinite line
- **WHEN** a system has an infinite line with `Q′` and the voltage is asked between points at distances
  `r_A` and `r_B` from it
- **THEN** `U_AB = Q′/(2π·ε)·ln(r_B / r_A)` within 1e-6 relative

#### Scenario: Voltage is antisymmetric
- **WHEN** `voltage(A, B)` and `voltage(B, A)` are both asked
- **THEN** one is the negative of the other

### Requirement: Force on a source
`System.force_on(source)` SHALL return the electric force on a source from all other sources in the
system, as a vector result in newtons. The source's own field SHALL NOT act on itself. For a point
charge the force SHALL be `Q·E_others` at its position, with a formula when one is available. For a
finite distributed body (segment, ring, arc, disc, sphere surface, ball), uniform or not, the force
SHALL be calculated by numeric integration over the body, numeric only, within 1e-6 relative. For an infinite body the call SHALL raise an error that
says forces on infinite bodies are not supported yet. A source that is not in the system SHALL raise an
error.

#### Scenario: Book problem 4 (chapter 1)
- **WHEN** a system in air has `Q1 = 20 pC` at (−a, 0, 0), `Q2 = 20 pC` at (a, 0, 0) and
  `Q3 = −50 pC` at (0, 2a, 0) with `a = 0.2 m`, and the force on Q3 is asked
- **THEN** the force is (0, −8.04e-11, 0) N to 3 significant digits

#### Scenario: Newton's third law
- **WHEN** a system has a point charge and a charged ring, and the force on each is asked
- **THEN** the two forces are equal in size and opposite in direction within 1e-6 relative

#### Scenario: Force on a ball from a point charge
- **WHEN** a system has a ball with uniform charge `Q_b` centred at the origin and a point charge `Q`
  outside it at distance `d`, and the force on the ball is asked
- **THEN** the force equals that between two point charges `Q_b` and `Q` at distance `d` within 1e-6
  relative

#### Scenario: Infinite body
- **WHEN** a user asks `force_on` for an infinite line
- **THEN** an error is raised that says this is not supported yet

### Requirement: Formula results from a system
When the system or the evaluation point uses a `Param` or `Var`, `E`, `V`, `voltage` and `force_on`
SHALL return a formula by summing the sources' formulas, following the formula availability rules of
the results capability. `ε₀` SHALL appear as a symbol in formulas, and a numeric `ε_r` SHALL appear as
its number.

#### Scenario: Strip formula
- **WHEN** a system has `Strip(rho_s, x=(-a, a), y=0)` with `rho_s`, `a` as Params and `E` is asked at
  `(0, h, 0)` with `h` a Param
- **THEN** the result's formula is equivalent to `ρ_s/(π·ε₀)·arctg(a/h)` in the y component and 0 in
  the others
