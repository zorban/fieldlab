"""Zadatak 9, glava 1 (vektor električnog polja), i zadatak 47, glava 2 (potencijal).

Postavka (našim rečima): u vazduhu su tri mala naelektrisana tela, na tri koordinatne ose na
istom rastojanju a od koordinatnog početka: Q u tački A(a, 0, 0), Q u tački B(0, a, 0) i -2Q u
tački C(0, 0, a). Traže se vektor električnog polja i njegov intenzitet u tački M(a, a, a)
(zadatak 9) i potencijal u koordinatnom početku, sa referentnom tačkom u beskonačnosti
(zadatak 47).

Zbirka daje rezultate kao formule u Q i a, pa su Q i a ovde parametri (Param): fieldlab daje
formulu, a uz nju i broj za vrednosti Q = 1 nC i a = 10 cm, koje smo sami izabrali.

Pokretanje:  python zadatak_009.py   (ispiše rezultate, pa otvori prozor sa promptom)
"""

from fieldlab import Param, PointCharge, System
from fieldlab.units import cm, nC

Q = Param("Q", 1 * nC)
a = Param("a", 10 * cm)
M = (a, a, a)


def make_system():
    """Sistem iz zadatka: tri tačkasta naelektrisanja na osama."""
    s = System(medium="air")
    s.add(PointCharge(Q, at=(a, 0, 0), name="Q1"))
    s.add(PointCharge(Q, at=(0, a, 0), name="Q2"))
    s.add(PointCharge(-2 * Q, at=(0, 0, a), name="Q3"))
    return s


def results(s):
    """Rezultati zadatka: oznaka -> rezultat."""
    E = s.E(at=M)
    return {
        "Polje u tački M": E,
        "Intenzitet polja u tački M": E.magnitude,
        "Potencijal u koordinatnom početku": s.V(at=(0, 0, 0)),
    }


def make_view(s):
    """Slika sistema u 3D: linije polja, tačka M i vektor polja u njoj."""
    return (s.view().title("Задатак 9: поље у тачки $M$")
            .field_lines().point(M, "M").field_vectors(at=[M]))


def main():
    s = make_system()
    for label, result in results(s).items():
        print(f"{label}: {result}")
    # Potencijal u početku je 0: doprinosi Q, Q i -2Q sa istog rastojanja a se poništavaju.
    view = make_view(s)
    view.window()


if __name__ == "__main__":
    main()
