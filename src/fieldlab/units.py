"""SI units with prefixes, angle units and physical constants.

Every unit is a plain float: its size in base SI units. Multiplying a number by a unit gives the
value in SI, so ``20 * pC == 20e-12`` (coulombs) and ``30 * kV / cm == 3e6`` (volts per metre).
Derived units come from arithmetic: ``nC / m**2``, ``kV / cm``.

Micro prefixes exist both as ``u`` and as the Greek letter ``μ`` (``uC`` and ``μC``).

Example::

    from fieldlab.units import pC, mm, kV, cm, deg
    Q = 20 * pC
    a = 5 * mm
    E_kr = 30 * kV / cm
    angle = 180 * deg     # == pi
"""

import math

# --- length -------------------------------------------------------------------------------------
m = 1.0
km = 1e3
cm = 1e-2
mm = 1e-3
um = 1e-6
nm = 1e-9

# --- charge -------------------------------------------------------------------------------------
C = 1.0
mC = 1e-3
uC = 1e-6
nC = 1e-9
pC = 1e-12

# --- potential and voltage ----------------------------------------------------------------------
V = 1.0
mV = 1e-3
kV = 1e3
MV = 1e6

# --- force --------------------------------------------------------------------------------------
N = 1.0
mN = 1e-3
uN = 1e-6
nN = 1e-9

# --- capacitance --------------------------------------------------------------------------------
F = 1.0
uF = 1e-6
nF = 1e-9
pF = 1e-12

# --- energy -------------------------------------------------------------------------------------
J = 1.0
mJ = 1e-3
uJ = 1e-6

# --- Greek micro prefix ---------------------------------------------------------------------------
μm = um
μC = uC
μN = uN
μF = uF
μJ = uJ

# --- angles (always radians internally) ---------------------------------------------------------
rad = 1.0
deg = math.pi / 180

# --- physical constants -------------------------------------------------------------------------
#: Vacuum permittivity, CODATA 2022 [F/m].
epsilon_0 = 8.8541878188e-12
eps0 = epsilon_0
#: Elementary charge [C] (exact).
e = 1.602176634e-19

__all__ = [
    "MV",
    "C",
    "F",
    "J",
    "N",
    "V",
    "cm",
    "deg",
    "e",
    "eps0",
    "epsilon_0",
    "kV",
    "km",
    "m",
    "mC",
    "mJ",
    "mN",
    "mV",
    "mm",
    "nC",
    "nF",
    "nN",
    "nm",
    "pC",
    "pF",
    "rad",
    "uC",
    "uF",
    "uJ",
    "uN",
    "um",
    "μC",
    "μF",
    "μJ",
    "μN",
    "μm",
]
