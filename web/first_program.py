from fieldlab import PointCharge, System
from fieldlab.units import m, pC

# Tri tačkasta naelektrisanja i sila kojom prva dva deluju na treće.
a = 0.2 * m
s = System(medium="air")
s.add(PointCharge(20 * pC, at=(-a, 0, 0), name="Q1"))
s.add(PointCharge(20 * pC, at=(a, 0, 0), name="Q2"))
q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * a, 0), name="Q3"))

print(s.force_on(q3))

# Slika: okreći je mišem. Promeni neko naelektrisanje pa pokreni ponovo.
view = s.view()
view.field_lines()
view.forces(on=q3)
view.window()
