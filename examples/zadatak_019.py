"""Zadatak 19, glava 1 (polje naelektrisanog štapa).

Postavka (našim rečima): na x-osi, od x = -a do x = a, je tanak štap (dužina 2a) sa ukupnim
naelektrisanjem Q, jednako gustim duž celog štapa; oko njega je vazduh. Pitanje je kakvo je
električno polje u tački P(x0, 0, 0) na produžetku štapa, za x0 > a (ovde i za x0 < -a).

Q i a su parametri (Param), a x0 je promenljiva (Var), pa fieldlab daje polje kao formulu u x0.
Za brojeve smo izabrali Q = 1 nC i a = 10 cm.

Pokretanje:  python zadatak_019.py   (ispiše rezultate, pa otvori prozor sa promptom)
"""

from fieldlab import LineSegment, Param, System, Var
from fieldlab.units import cm, nC

Q = Param("Q", 1 * nC)
a = Param("a", 10 * cm)
x0 = Var("x0")


def make_system():
    """Sistem iz zadatka: ravnomerno naelektrisan štap od (-a, 0, 0) do (a, 0, 0)."""
    s = System(medium="air")
    s.add(LineSegment((-a, 0, 0), (a, 0, 0), Q=Q, name="Q"))
    return s


def results(s):
    """Rezultati zadatka: oznaka -> rezultat."""
    E = s.E(at=(x0, 0, 0))
    # fieldlab piše polje sa |a - x0| i |a + x0|. Van štapa (|x0| > a) to je isto što i
    # oblik iz Zbirke, Q·sgn(x0) / (4·π·ε₀·(x0² - a²)): polje je duž ose i usmereno od štapa
    # (za Q > 0).
    return {
        "Polje na osi štapa": E,
        "Polje u x0 = 2a": E(x0=2 * a.value),
        "Polje u x0 = -2a": E(x0=-2 * a.value),
    }


def make_view(s):
    """Presek z = 0: linije polja, ekvipotencijale, tačka P u x0 = 1,5a i vektor polja u njoj."""
    P = (1.5 * a, 0, 0)
    return (s.view(cross_section="z=0").title("Задатак 19: поље на оси штапа")
            .field_lines().equipotentials().point(P, "P").field_vectors(at=[P]))


def main():
    s = make_system()
    for label, result in results(s).items():
        print(f"{label}: {result}")
    view = make_view(s)
    view.window()


if __name__ == "__main__":
    main()
