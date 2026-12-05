# units Specification

## Purpose

Lets students write problem input in SI units with the prefixes used in exam problems (`pC`, `nC`,
`mm`, `kV/cm`), and gives the physical constants the calculations use.

## Requirements

### Requirement: SI unit and prefix constants
The package SHALL provide a `fieldlab.units` module with constants whose values are the size of the
unit in base SI units, so that multiplying a number by a unit gives the value in SI. It SHALL provide
at least:
- length: `m`, `cm`, `mm`, `um`, `nm`, `km`
- charge: `C`, `mC`, `uC`, `nC`, `pC`
- potential and voltage: `V`, `mV`, `kV`, `MV`
- force: `N`, `mN`, `uN`, `nN`
- capacitance: `F`, `uF`, `nF`, `pF`
- energy: `J`, `mJ`, `uJ`
Each micro-prefixed unit SHALL also be available with the Greek letter `μ` (for example `μC`).
Derived units SHALL be expressible by arithmetic on these constants (for example `kV / cm`,
`nC / m**2`).

#### Scenario: Prefixed charge
- **WHEN** a user writes `20 * pC`
- **THEN** the value equals `20e-12` (coulombs)

#### Scenario: Derived unit
- **WHEN** a user writes `30 * kV / cm`
- **THEN** the value equals `3e6` (volts per metre)

#### Scenario: Surface density
- **WHEN** a user writes `1 * nC / m**2`
- **THEN** the value equals `1e-9` (coulombs per square metre)

#### Scenario: Greek micro prefix
- **WHEN** a user writes `2 * μC`
- **THEN** the value equals `2 * uC`

### Requirement: Angle units
The units module SHALL provide `rad = 1` and `deg = π/180`, so that angles (for example the angle range
of an arc) can be written in degrees. Angles SHALL be taken in radians everywhere.

#### Scenario: Semi-ring in degrees
- **WHEN** a user writes `180 * deg`
- **THEN** the value equals π

### Requirement: Physical constants
The units module SHALL provide the vacuum permittivity `epsilon_0` (alias `eps0`) with the CODATA 2022
value 8.8541878188e-12 F/m, and the elementary charge `e` with the value 1.602176634e-19 C. All
calculations SHALL use this value of `epsilon_0`.

#### Scenario: Vacuum permittivity
- **WHEN** a user reads `fieldlab.units.epsilon_0`
- **THEN** the value is 8.8541878188e-12
