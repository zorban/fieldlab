"""Render the pictures for the gallery's index to examples/slike/zadatak_NNN.png.

    uv run python scripts/gallery_images.py               # every example, medium quality
    uv run python scripts/gallery_images.py zadatak_027   # one example

Run it after adding or changing an example, and after a change to the default look (the same
changes that call for scripts/render_review.py). The tests check that every example has a
picture, not that the picture is up to date.
"""

from __future__ import annotations

import importlib.util
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
PICTURES = EXAMPLES / "slike"


def load(name: str):
    spec = importlib.util.spec_from_file_location(f"gallery_{name}", EXAMPLES / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(names: list[str]) -> None:
    names = names or sorted(p.stem for p in EXAMPLES.glob("zadatak_*.py"))
    PICTURES.mkdir(exist_ok=True)
    for name in names:
        start = time.time()
        ex = load(name)
        made = ex.make_system()
        view = ex.make_view(*(made if isinstance(made, tuple) else (made,)))
        path = view.render(PICTURES / f"{name}.png", quality="medium")
        print(f"{path.relative_to(ROOT)}  ({time.time() - start:.0f} s)")


if __name__ == "__main__":
    main(sys.argv[1:])
