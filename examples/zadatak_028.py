"""Zadatak 28, glava 1 (polje polukružnog vlakna).

Postavka (našim rečima): tanko vlakno u obliku polukruga poluprečnika a leži u ravni z = 0, sa
centrom u koordinatnom početku, na strani y < 0: ide od tačke (a, 0, 0) preko (0, -a, 0) do
(-a, 0, 0). Ravnomerno je naelektrisano ukupnim naelektrisanjem Q. Sredina je vazduh. Traži se
vektor električnog polja u tački M(0, 0, z) na z-osi.

Q i a su parametri (Param), a z je promenljiva (Var). Za brojeve smo izabrali Q = 1 nC i
a = 10 cm. Za razliku od pune konture (zadatak 27), polje ovde ima i y-komponentu: vlakno je
samo s jedne strane, pa polje u centru gleda ka praznoj strani (+y za Q > 0).

Pokretanje:  python zadatak_028.py   (ispiše rezultate, pa otvori prozor sa promptom)
"""

from fieldlab import Arc, Param, System, Var
from fieldlab.units import cm, deg, nC

Q = Param("Q", 1 * nC)
a = Param("a", 10 * cm)
z = Var("z")


def make_system():
    """Sistem iz zadatka: polukrug od ugla 180° do 360°, tj. na strani y < 0."""
    s = System(medium="air")
    s.add(Arc(a, (180 * deg, 360 * deg), Q=Q, name="Q"))
    return s


def results(s):
    """Rezultati zadatka: oznaka -> rezultat."""
    E = s.E(at=(0, 0, z))
    return {
        "Polje u tački M(0, 0, z)": E,
        "Polje u centru (z = 0)": E(z=0),
        "Polje u z = a": E(z=a.value),
    }


def make_view(s):
    """Slika u 3D: linije polja, centar O i tačka M u z = a, sa vektorima polja u njima."""
    O, M = (0, 0, 0), (0, 0, a)
    return (s.view().title("Задатак 28: поље полукружног влакна")
            .field_lines().point(O, "O").point(M, "M").field_vectors(at=[O, M]))


def main():
    s = make_system()
    for label, result in results(s).items():
        print(f"{label}: {result}")
    view = make_view(s)
    view.window()


if __name__ == "__main__":
    main()
