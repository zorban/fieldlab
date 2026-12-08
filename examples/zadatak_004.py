"""Zadatak 4, glava 1 (Kulonov zakon): sila na treće naelektrisanje.

Postavka (našim rečima): u vazduhu su tri mala naelektrisana tela. Dva, sa po 20 pC, stoje na
x-osi u tačkama (-a, 0, 0) i (a, 0, 0); treće, sa -50 pC, je na y-osi u tački (0, 2a, 0).
Dužina a je 0,2 m. Traži se vektor sile kojom prva dva tela deluju na treće.

Primer računa silu u brojevima i crta sistem: linije polja i silu na Q3.

Pokretanje:  python zadatak_004.py   (ispiše rezultat, pa otvori prozor sa promptom)
"""

from fieldlab import PointCharge, System
from fieldlab.units import m, pC


def make_system():
    """Sistem iz zadatka; vraća sistem i telo Q3 na koje se traži sila."""
    a = 0.2 * m
    s = System(medium="air")
    s.add(PointCharge(20 * pC, at=(-a, 0, 0), name="Q1"))
    s.add(PointCharge(20 * pC, at=(a, 0, 0), name="Q2"))
    q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * a, 0), name="Q3"))
    return s, q3


def results(s, q3):
    """Rezultati zadatka: oznaka -> rezultat."""
    return {"Sila na Q3": s.force_on(q3)}


def make_view(s, q3):
    """Slika sistema: linije polja i sila na Q3."""
    return s.view().title("Задатак 4: сила на $Q_3$").field_lines().forces(on=q3)


def main():
    s, q3 = make_system()
    for label, result in results(s, q3).items():
        print(f"{label}: {result}")
    # Prozor se okreće i zumira mišem; u promptu pored njega su s, q3 i view.
    view = make_view(s, q3)
    view.window()


if __name__ == "__main__":
    main()
