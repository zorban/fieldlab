"""Starter files for a new project: ``python -m fieldlab.start``.

Writes ``my_problem.py``, a first program to change, and ``examples/``, the examples from the
gallery, into the current folder. Files that already exist are left as they are.
"""

from __future__ import annotations

import sys
from pathlib import Path

FIRST_PROGRAM = '''\
"""Moj prvi zadatak: promeni naelektrisanja i pokreni ponovo.

Pokretanje u terminalu, u ovom folderu:  uv run my_problem.py
"""

from fieldlab import PointCharge, System
from fieldlab.units import m, pC


def main():
    a = 0.2 * m
    s = System(medium="air")
    s.add(PointCharge(20 * pC, at=(-a, 0, 0), name="Q1"))
    s.add(PointCharge(20 * pC, at=(a, 0, 0), name="Q2"))
    q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * a, 0), name="Q3"))
    print("Sila na Q3:", s.force_on(q3))

    # Prozor se okreće i uveličava mišem, a zatvara tasterom q.
    view = s.view()
    view.field_lines()
    view.forces(on=q3)
    view.window()


if __name__ == "__main__":
    main()
'''


def example_files() -> list[Path]:
    """The gallery's examples: inside an installed wheel, or in the checkout's ``examples/``."""
    package = Path(__file__).resolve().parent
    for folder in (package / "examples", package.parents[1] / "examples"):
        files = sorted(folder.glob("zadatak_*.py"))
        if files:
            return files
    return []


def write_starter_files(folder: Path) -> list[Path]:
    """Write the starter files that ``folder`` does not have yet; return those written."""
    wanted = {folder / "my_problem.py": FIRST_PROGRAM}
    for example in example_files():
        wanted[folder / "examples" / example.name] = example.read_text(encoding="utf-8")
    written = []
    for path, text in wanted.items():
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            written.append(path)
    return written


def main() -> int:
    folder = Path.cwd()
    written = write_starter_files(folder)
    for path in written:
        print(f"Napravljen fajl: {path.relative_to(folder)}")
    if not written:
        print("Svi početni fajlovi već postoje; ništa nije promenjeno.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
