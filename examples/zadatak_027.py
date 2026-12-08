"""Zadatak 27, glava 1 (polje kružne konture), i zadatak 55, glava 2 (njen potencijal).

Postavka (našim rečima): u ravni z = 0 je kružni prsten od tanke žice, poluprečnika a, sa
centrom u koordinatnom početku; naelektrisanje po jedinici dužine žice je svuda isto, Q' > 0.
Oko njega je vazduh. Pitanja su: kakvo je polje na z-osi i gde je na toj osi najjače
(zadatak 27), i koliki je potencijal na z-osi prema beskonačno dalekoj tački (zadatak 55).

Q' i a su parametri (Param), a z je promenljiva (Var). Za brojeve smo izabrali Q' = 1 nC/m i
a = 10 cm. Najjače polje tražimo kao u Zbirci: izvod polja po z izjednačimo sa nulom. Rezultat
fieldlab-a je obična sympy formula, pa to radi sympy.

Pokretanje:  python zadatak_027.py   (ispiše rezultate, pa otvori prozor sa promptom)
"""

import sympy

from fieldlab import Param, Ring, System, Var, sqrt
from fieldlab.units import cm, m, nC

Q_prime = Param("Q_prime", 1 * nC / m)
a = Param("a", 10 * cm)
z = Var("z")
# a/√2 napisano kao √(a²/2): sqrt(2) od običnog broja daje decimalni broj, pa bi formula za
# najjače polje dobila 0.19245 umesto √3/9.
M1 = (0, 0, sqrt(a**2 / 2))
M2 = (0, 0, -sqrt(a**2 / 2))


def make_system():
    """Sistem iz zadatka: ravnomerno naelektrisana kružna kontura u ravni z = 0."""
    s = System(medium="air")
    s.add(Ring(a, Q_prime=Q_prime, name="Q'"))
    return s


def results(s):
    """Rezultati zadatka: oznaka -> rezultat."""
    E = s.E(at=(0, 0, z))
    # Polje na osi ima samo z-komponentu; gde joj je izvod po z nula, polje je najjače.
    z_max = sympy.solve(sympy.diff(E.z.formula, z.expr), z.expr)
    return {
        "Polje na osi": E,
        "Potencijal na osi": s.V(at=(0, 0, z)),
        "Polje je najjače u z": z_max,
        "Najjače polje (z = a/√2)": s.E(at=M1),
    }


def make_view(s):
    """Presek x = 0, kroz osu: linije polja, ekvipotencijale i tačke najjačeg polja."""
    return (s.view(cross_section="x=0").title("Задатак 27: поље на оси контуре")
            .field_lines().equipotentials()
            .point(M1, "M_1").point(M2, "M_2"))


def main():
    s = make_system()
    for label, result in results(s).items():
        print(f"{label}: {result}")
    view = make_view(s)
    view.window()


if __name__ == "__main__":
    main()
