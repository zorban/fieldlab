"""Render review images of FieldLab views to media/review/ (to look at by eye).

    uv run python scripts/render_review.py            # medium quality
    uv run python scripts/render_review.py low        # faster

Check: colours (red +, blue −), Cyrillic words (ђ ћ љ њ џ ј) and Latin ones (č ć š ž đ), names and
formulas in Latin, text and formulas on one baseline, the legend, lines that end on charges.
"""

from __future__ import annotations

import sys
import time
import warnings
from pathlib import Path

from fieldlab import Ball, Disc, PointCharge, Ring, Strip, System, cos
from fieldlab.coords import phi
from fieldlab.errors import FieldLabWarning
from fieldlab.units import cm, m, nC, pC

OUT = Path("media/review")
A = 0.2 * m


def problem_4():
    s = System(medium="air")
    s.add(PointCharge(20 * pC, at=(-A, 0, 0), name="Q1"))
    s.add(PointCharge(20 * pC, at=(A, 0, 0), name="Q2"))
    q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * A, 0), name="Q3"))
    return s, q3


def p4_all_layers():
    s, q3 = problem_4()
    v = s.view().title("Задатак 4: сила на $Q_3$ — ђ ћ љ њ џ ј")
    return (v.field_lines().equipotentials().field_vectors(density=4)
            .forces(on=q3, components=True).point((0, A, 0), "A"))


def dipole_section():
    s = System()
    s.add(PointCharge(1 * nC, at=(-5 * cm, 0, 0), name="Q1"))
    s.add(PointCharge(-1 * nC, at=(5 * cm, 0, 0), name="Q2"))
    return (s.view(cross_section="z=0").title("Диполь у пресеку")
            .field_lines().equipotentials(labels=True).field_vectors())


def ring_3d():
    s = System()
    s.add(Ring(10 * cm, Q=1 * nC, name="K"))
    return s.view().title("Наелектрисани прстен").field_lines(plane="z=0")


def ring_cos_phi():
    s = System()
    s.add(Ring(10 * cm, Q_prime=2 * nC / m * cos(phi), name="K"))
    return (s.view(cross_section="z=0").title(r"Прстен, $Q' = Q'_0 \cos\varphi$")
            .field_lines().equipotentials())


def disc_vectors():
    s = System()
    s.add(Disc(10 * cm, Q=2 * nC, name="D"))
    return s.view().title("Диск: вектори поља").field_vectors()


def strip_section():
    s = System(reference=(0, -20 * cm, 0))
    s.add(Strip(5 * nC / m**2, x=(-10 * cm, 10 * cm), y=10 * cm, name="T"))
    v = s.view(cross_section="z=0").title("Трака изнад пресека, референтна тачка $y = -20$ cm")
    return v.field_lines().equipotentials(labels=True)


def ball_lines():
    s = System()
    s.add(Ball(8 * cm, Q=3 * nC, name="L"))
    s.add(PointCharge(-1 * nC, at=(25 * cm, 0, 0), name="Q"))
    return s.view().title("Лопта и тачкасто наелектрисање").field_lines()


def off_plane_section():
    s = System()
    s.add(PointCharge(1 * nC, at=(0, 0, 8 * cm), name="Q1"))
    s.add(PointCharge(-1 * nC, at=(15 * cm, 0, 0), name="Q2"))
    return s.view(cross_section="z=0").field_vectors().field_lines()


def p4_latin():
    s, q3 = problem_4()
    v = s.view(alphabet="latin").title("Zadatak 4: sila na $Q_3$ — č ć š ž đ")
    return v.field_lines().forces(on=q3, components=True).point((0, A, 0), "A")


CASES = [
    ("01_zadatak4_svi_slojevi", p4_all_layers),
    ("02_dipol_presek", dipole_section),
    ("03_prsten_3d", ring_3d),
    ("04_prsten_cos_phi", ring_cos_phi),
    ("05_disk_vektori", disc_vectors),
    ("06_traka_presek", strip_section),
    ("07_lopta", ball_lines),
    ("08_van_ravni_upozorenje", off_plane_section),
    ("09_zadatak4_latinica", p4_latin),
]


def main(quality: str = "medium") -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, make in CASES:
        t = time.perf_counter()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", FieldLabWarning)
            path = make().render(OUT / f"{name}.png", quality=quality)
        print(f"{path}  {time.perf_counter() - t:.1f} s")
        for w in caught:
            if issubclass(w.category, FieldLabWarning):
                print(f"    warning: {w.message}")


if __name__ == "__main__":
    main(*sys.argv[1:])
