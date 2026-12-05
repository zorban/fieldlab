# charge-sources Specification

## Purpose

Provides the first charge building blocks (point, segment, infinite line, ring, arc, disc, very long
strip, sphere surface and ball), with uniform or function-defined charge, and one shared way to
calculate their electric field `E` and potential `V`, so that a system can add up any mix of them.

## Requirements

### Requirement: Shared field and potential contract
Every charge source SHALL calculate `E` (in V/m) and `V` (in V) in a medium of given `ε_r`, at a single
point or at many points at once (an array of shape N×3). The result for many points SHALL equal the
results for each point taken alone. Coordinates SHALL be Cartesian, in metres, given as `(x, y, z)`.

#### Scenario: Many points at once
- **WHEN** a source is evaluated at an N×3 array of points
- **THEN** an N×3 array of `E` vectors and an array of N potentials are returned
- **AND** each row equals the value for that point alone

#### Scenario: Medium scaling
- **WHEN** a source is evaluated in a medium with `ε_r = 4`
- **THEN** `E` and `V` are one quarter of their values in vacuum

### Requirement: Charge given as total or as density
A finite body SHALL accept its charge either as the total charge `Q` or as its density: `Q_prime`
(line density `Q′`, C/m) for a segment, ring or arc; `rho_s` (C/m²) for a disc or sphere surface;
`rho` (C/m³) for a ball. Exactly one of the two SHALL be given. A total charge `Q` SHALL mean a uniform
density. A density SHALL be either a number or `Param` (uniform), or a function of the body's
coordinates (see "Charge density given as a function"). An infinite body (infinite line, strip) SHALL
accept only its density. Charges and densities MAY be negative or zero.

#### Scenario: Total charge on a ring
- **WHEN** a user creates a ring of radius `a` with `Q = 1 nC`
- **THEN** its line density is `Q / (2π a)`

#### Scenario: Both total and density given
- **WHEN** a user gives both `Q` and `Q_prime` to a segment
- **THEN** an error is raised that says to give exactly one of them

#### Scenario: Total charge on an infinite body
- **WHEN** a user gives `Q` to an infinite line
- **THEN** an error is raised that says an infinite line takes `Q_prime`

### Requirement: Charge density given as a function
A density SHALL be accepted as a function of the body's coordinates in either of two forms:
- an expression built from the coordinate symbols in `fieldlab.coords` (`x`, `y`, `z`, `s`, `r`,
  `theta`, `phi`) together with numbers, Params and the math helpers, for example `rho0 * r / a`;
- a Python function whose parameter names are coordinate names, for example `lambda r: 3 * r**2`.
  A Python function SHALL give numeric results only.

Each body SHALL accept only these coordinates:

| Body | Coordinates |
|---|---|
| LineSegment | `x`, `y`, `z` (global), `s` (distance from `start`) |
| Ring, Arc | `phi`, `x`, `y`, `z` |
| Disc | `r` (distance from the centre), `phi`, `x`, `y`, `z` |
| Strip | only the coordinate given as the width range (for example `x` in `Strip(rho_s, x=(-a, a), y=-h)`) |
| SphereSurface | `theta`, `phi`, `x`, `y`, `z` |
| Ball | `r` (distance from the centre) |

A point charge and an infinite line SHALL accept only a uniform charge. Using a coordinate a body does
not accept SHALL raise an error that lists the coordinates it does accept. A ball density that depends
on anything other than `r` SHALL raise an error that says this is not supported yet. `E` and `V` of a
body with a function-defined density SHALL always have a numeric value; their formulas follow the
formula availability rules of the results capability.

#### Scenario: Line density as a function of x
- **WHEN** a user creates `LineSegment((0, 0, 0), (a, 0, 0), Q_prime=Q0 * x / a)`
- **THEN** its total charge is `Q0·a/2`
- **AND** `E` at any point off the segment agrees with a direct numeric Coulomb integral within 1e-6
  relative

#### Scenario: Python function
- **WHEN** a user creates `Ball(a, rho=lambda r: 3 * r**2)`
- **THEN** `E` and `V` are numeric results without a formula

#### Scenario: Coordinate the body does not accept
- **WHEN** a user creates `Ring(a, Q_prime=Q0 * theta)`
- **THEN** an error is raised that lists `phi`, `x`, `y`, `z` as the accepted coordinates

#### Scenario: Ball density that depends on direction
- **WHEN** a user creates `Ball(a, rho=rho0 * cos(theta))`
- **THEN** an error is raised that says a ball density may only depend on `r` for now

### Requirement: Angles on rings, arcs, discs and spheres
A ring, arc, disc or sphere surface SHALL define the angle `phi` in the plane perpendicular to its
`normal` (for a sphere surface, its `axis`, default the z axis), measured from a `zero_direction` and
increasing counter-clockwise when seen from the tip of the normal. The default `zero_direction` SHALL be
the projection of the x axis onto that plane, or of the y axis when the normal is parallel to the x
axis. On a sphere surface, `theta` SHALL be the angle from its axis. A `zero_direction` parallel to the
normal SHALL raise an error.

#### Scenario: Default angles in the xy plane
- **WHEN** an arc has normal (0, 0, 1) and no `zero_direction`
- **THEN** `phi = 0` is on the +x axis and `phi = 90°` is on the +y axis

### Requirement: Point charge
`PointCharge(Q, at=(x, y, z))` SHALL give the Coulomb field and potential of a point charge, with
`V = 0` at infinity. A formula SHALL be available at every point.

#### Scenario: Coulomb field
- **WHEN** a 1 nC point charge at the origin is evaluated at (1 m, 0, 0) in vacuum
- **THEN** `E` is (8.988e0, 0, 0) V/m within 1e-6 relative and `V` is 8.988 V within 1e-6 relative

### Requirement: Line segment
`LineSegment(start, end, Q | Q_prime)` SHALL give the field and potential of a straight segment with
uniform charge between two points, with `V = 0` at infinity. A formula SHALL be available at every
point not on the segment, including points on the segment's line outside the segment.

#### Scenario: Point on the perpendicular bisector
- **WHEN** a segment from (-L, 0, 0) to (L, 0, 0) with line density `Q′` is evaluated at (0, d, 0)
- **THEN** `E` is `(0, Q′·L / (2π·ε·d·√(L² + d²)), 0)` within 1e-6 relative

#### Scenario: Point on the extension of the segment
- **WHEN** the same segment is evaluated at (2L, 0, 0)
- **THEN** `E` is along +x with value `Q′/(4π·ε)·(1/L − 1/(3L))` within 1e-6 relative

### Requirement: Infinite line
`InfiniteLine(Q_prime, through=(x, y, z), direction=(dx, dy, dz))` SHALL give the field
`Q′ / (2π·ε·r)` directed away from the line, where `r` is the distance from the line. The default
direction SHALL be the z axis. Its potential SHALL be defined only relative to a reference point (see
"Potential of infinite sources"). A formula SHALL be available at every point not on the line.

#### Scenario: Field of a line along z
- **WHEN** a line along z through the origin with `Q′` is evaluated at (0, 2 m, 5 m)
- **THEN** `E` is `(0, Q′/(4π·ε·1 m), 0)` within 1e-6 relative

### Requirement: Ring
`Ring(radius, Q | Q_prime, center=(0, 0, 0), normal=(0, 0, 1))` SHALL give the field and potential of
a circular ring with uniform charge, with `V = 0` at infinity, at any point not on the ring itself. A
formula SHALL be available on the ring's axis. Off the axis the result SHALL be numeric only.

#### Scenario: Field on the axis
- **WHEN** a ring of radius `a` with charge `Q` in the plane z = 0 is evaluated at (0, 0, z)
- **THEN** `E` is `(0, 0, Q·z / (4π·ε·(a² + z²)^(3/2)))` within 1e-6 relative

#### Scenario: Field at the center
- **WHEN** a ring is evaluated at its center
- **THEN** `E` is the zero vector and `V` is `Q / (4π·ε·a)`

#### Scenario: Off-axis point
- **WHEN** a ring is evaluated at a point off its axis and not on the ring
- **THEN** `E` and `V` agree with a direct numeric Coulomb integral over the ring within 1e-6 relative

### Requirement: Arc
`Arc(radius, angles=(phi1, phi2), Q | Q_prime, center=(0, 0, 0), normal=(0, 0, 1), zero_direction=...)`
SHALL give the field and potential of a part of a ring between two angles, with `V = 0` at infinity,
at any point not on the arc itself. The angle range SHALL be positive and at most 2π; otherwise an
error SHALL name `angles`. For a uniform charge, a formula SHALL be available on the arc's axis,
including its centre. Off the axis the result SHALL be numeric only. An arc over the full 2π SHALL give
the same results as a ring.

#### Scenario: Semi-ring at its centre
- **WHEN** `Arc(a, angles=(0, 180 * deg), Q_prime=Q′)` is evaluated at its centre
- **THEN** `E` is `(0, −Q′/(2π·ε·a), 0)` and `V` is `Q′/(4·ε)` within 1e-6 relative

#### Scenario: Full circle
- **WHEN** an arc over 0–360° and a ring with the same radius and charge are evaluated at the same
  off-axis point
- **THEN** their `E` and `V` agree within 1e-9 relative

### Requirement: Disc
`Disc(radius, Q | rho_s, center=(0, 0, 0), normal=(0, 0, 1))` SHALL give the field and potential of a
flat circular disc with uniform surface charge, with `V = 0` at infinity. A formula SHALL be available
on the disc's axis. Off the axis the result SHALL be numeric only.

#### Scenario: Field on the axis
- **WHEN** a disc of radius `a` with `ρ_s` in the plane z = 0 is evaluated at (0, 0, z) with z > 0
- **THEN** `E` is `(0, 0, ρ_s/(2ε)·(1 − z/√(z² + a²)))` within 1e-6 relative

#### Scenario: Far from the disc
- **WHEN** a disc with total charge `Q` is evaluated at a distance of 1000 radii
- **THEN** `E` and `V` equal those of a point charge `Q` at its center within 1e-5 relative

### Requirement: Very long strip
`Strip(rho_s, ...)` SHALL give the field and potential of an infinitely long flat strip with uniform
surface charge. It SHALL be placed with two coordinate keywords out of `x`, `y`, `z`: one given as a
range `(start, end)` for the strip's width, and one given as a single value for the plane the strip lies
in. The strip SHALL be infinitely long along the third axis. For example
`Strip(rho_s, x=(-a, a), y=-h)` lies in the plane y = -h, spans -a ≤ x ≤ a and is long along z. Its
potential SHALL be defined only relative to a reference point. A formula SHALL be available at every
point not on the strip.

#### Scenario: Field above the strip center
- **WHEN** `Strip(rho_s, x=(-a, a), y=0)` is evaluated at (0, h, 0) with h > 0
- **THEN** `E` is `(0, ρ_s/(π·ε)·arctg(a/h), 0)` within 1e-6 relative

#### Scenario: Very wide strip
- **WHEN** a strip 10⁶ times wider than the distance to the evaluation point is evaluated near its
  middle
- **THEN** `E` equals the field of an infinite plane, `ρ_s/(2ε)`, within 1e-5 relative

#### Scenario: Invalid placement
- **WHEN** a user gives no range, two ranges, or all three of `x`, `y`, `z`
- **THEN** an error is raised that shows the correct form, for example `Strip(rho_s, x=(-a, a), y=-h)`

### Requirement: Sphere surface
`SphereSurface(radius, Q | rho_s, center=(0, 0, 0), axis=(0, 0, 1), zero_direction=...)` SHALL give the
field and potential of a charged spherical surface, with `V = 0` at infinity. For a uniform charge it
SHALL give `E = 0` and `V = Q/(4π·ε·a)` inside, and the field and potential of a point charge `Q` at
the centre outside, with a formula everywhere. For a function-defined `rho_s(theta, phi)` the result
SHALL be numeric only.

#### Scenario: Uniform sphere
- **WHEN** a uniform sphere surface of radius `a` with charge `Q` is evaluated at distance `r`
  from its centre
- **THEN** for `r < a`, `E = 0` and `V = Q/(4π·ε·a)`; for `r > a`, `E = Q/(4π·ε·r²)` directed
  radially and `V = Q/(4π·ε·r)`

#### Scenario: Cosine charge distribution
- **WHEN** a sphere surface with `rho_s = rho0 * cos(theta)` and axis z is evaluated at a point inside it
- **THEN** `E` is `(0, 0, −ρ0/(3ε))` within 1e-6 relative

### Requirement: Ball
`Ball(radius, Q | rho, center=(0, 0, 0))` SHALL give the field and potential of a ball with a volume
charge that is uniform or depends only on the distance `r` from the centre, with `V = 0` at infinity.
`E` and `V` SHALL be defined at every point, inside, on the surface and outside. They SHALL follow
from Gauss's law: `E(r) = Q_enc(r)/(4π·ε·r²)` directed radially, where `Q_enc(r)` is the charge within
radius `r`. A formula SHALL be available for a uniform ball, and for `rho(r)` where symbolic
integration succeeds.

#### Scenario: Uniform ball
- **WHEN** a uniform ball of radius `a` with charge `Q` is evaluated at distance `r < a`
- **THEN** `E = Q·r/(4π·ε·a³)` and `V = Q·(3a² − r²)/(8π·ε·a³)` within 1e-6 relative

#### Scenario: Density growing with r
- **WHEN** a ball has `rho = rho0 * r / a` and is evaluated at distance `r < a`
- **THEN** `E = ρ0·r²/(4ε·a)` within 1e-6 relative, with that formula

### Requirement: Total charge
Every finite body SHALL report its total charge with `total_charge()` as a scalar result in coulombs,
calculated as the integral of its density over the body. It SHALL carry a formula when the density is
uniform or an expression that sympy can integrate within the time limit, and SHALL be numeric only
otherwise. Asking an infinite body for its total charge SHALL raise an error that says its total
charge is infinite.

#### Scenario: Total charge of a ball
- **WHEN** a user asks `Ball(a, rho=rho0 * r / a).total_charge()` with `rho0` and `a` as Params
- **THEN** the result is `π·ρ0·a³`, with its number

#### Scenario: Total charge on a sphere
- **WHEN** a user asks the total charge of a sphere surface with `rho_s = rho0 * cos(theta)`
- **THEN** the result is 0

### Requirement: Potential of infinite sources
An infinite source (infinite line or strip) SHALL calculate its potential only relative to a given
reference point, where the potential is zero. Asked for a potential without a reference point, it
SHALL raise an error that explains that the potential of an infinite body has no zero at infinity, and
suggests giving a reference point or asking for a voltage between two points instead.

#### Scenario: Potential relative to a reference
- **WHEN** an infinite line along z through the origin is evaluated at distance `r` with the reference
  point at distance `r0`
- **THEN** `V` is `Q′/(2π·ε)·ln(r0/r)` within 1e-6 relative

### Requirement: Accuracy
At every point farther from the body than 1e-3 of the body's size (for a ball: at every point), `E`
and `V` SHALL agree with an independent direct numeric Coulomb integral over the body within 1e-6
relative to the magnitude of the result, and `E` SHALL agree with `−∇V` calculated by finite
differences. This SHALL hold for uniform and for function-defined densities.

#### Scenario: Independent check
- **WHEN** the test suite compares each source at a set of random points with a direct numeric
  integral of Coulomb's law
- **THEN** every comparison is within 1e-6 relative

### Requirement: Singular points and invalid geometry
Asking for `E` at a point that lies on a point charge, line charge, ring or arc, or on the surface of
a disc, strip or sphere surface, SHALL raise an error that explains why the field is not defined there
and asks for another point. Asking for `V` on a point charge, line charge, ring or arc SHALL raise the
same kind of error. `V` on a disc, strip or sphere surface SHALL be returned, because it is finite
there. A ball has no singular points. A point SHALL count as lying on a body when its distance from the
body is below 1e-9 of the body's size (segment length, ring, arc, disc or sphere radius, strip width),
or below 1e-12 m for a point charge or an infinite line. Invalid geometry (zero or negative radius,
zero-length segment, zero direction or normal vector, empty strip width, empty or larger than 2π arc
angle range) SHALL raise an error that names the invalid parameter.

#### Scenario: Field at a point charge
- **WHEN** `E` is requested at the position of a point charge
- **THEN** an error is raised that says the field is not defined at a point charge's position

#### Scenario: Potential on a disc
- **WHEN** `V` is requested at the center of a charged disc
- **THEN** `ρ_s·a/(2ε)` is returned

#### Scenario: Zero radius
- **WHEN** a user creates a ring with radius 0
- **THEN** an error is raised that names `radius`

#### Scenario: Field on a sphere surface
- **WHEN** `E` is requested at a point on a charged sphere surface
- **THEN** an error is raised that says the field jumps across a charged surface and asks for a point
  just inside or just outside

#### Scenario: Field on a ball's surface
- **WHEN** `E` is requested at a point on the surface of a charged ball
- **THEN** the field is returned
