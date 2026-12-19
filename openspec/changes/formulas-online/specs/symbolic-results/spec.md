# Spec Delta

## ADDED Requirements

### Requirement: LaTeX in the book's notation
The LaTeX of a formula SHALL follow the book's notation:
- in a product, the number comes first, then `π`, then `ε₀` and `ε_r`, then the other factors, with
  no multiplication sign except between two numbers;
- a name that ends in `_prime` has a prime (`Q_prime` as `Q'`), digits at the end of a name are a
  subscript, Greek letter names are Greek letters, and other names longer than one letter are upright;
- a decimal number has at most 6 significant digits, with a power of ten where the text form has an
  exponent, and a power of ten with exponent 0 is left out;
- each condition of a piecewise formula has the free variable on the left, as in the text form.
The LaTeX of a whole result, which notebooks show, SHALL have the same parts as its printed text:
name, formula, number, unit, and the note that there is no closed form.

#### Scenario: Order in a denominator
- **WHEN** a user asks for the LaTeX of `√2·Q/(16·π·ε₀·a²)`
- **THEN** the denominator is written as 16, π, ε₀, a², with no multiplication signs

#### Scenario: Line charge density
- **WHEN** a formula contains `Param("Q_prime", 1 * nC / m)`
- **THEN** its LaTeX shows `Q'`, and its square shows `Q'` raised to the power 2

#### Scenario: Two long names
- **WHEN** a formula is the product of `Param("width", ...)` and `a`
- **THEN** the LaTeX shows the word "width" in upright letters, visibly separated from `a`

#### Scenario: Decimal factor
- **WHEN** a formula has the factor 0.19245008972
- **THEN** its LaTeX shows 0.19245

#### Scenario: Piecewise condition
- **WHEN** a user asks for the LaTeX of the field of a ball of radius `a` at `(x, 0, 0)`
- **THEN** the conditions are `|x| ≤ a` and `|x| > a`

#### Scenario: Result that depends on a free variable
- **WHEN** a notebook shows a field `E` that depends on `x`
- **THEN** the formula is followed by the unit V/m
