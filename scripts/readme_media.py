"""Render the animation at the top of README.md to docs/images/three_charges.gif.

    uv run python scripts/readme_media.py

It draws the program in the README's "First program". Run it after changing that program or the
default look (like scripts/gallery_images.py). Needs ffmpeg on the PATH.
"""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from fieldlab import PointCharge, System
from fieldlab.units import m, pC

ROOT = Path(__file__).resolve().parents[1]
GIF = ROOT / "docs" / "images" / "three_charges.gif"
WIDTH, FPS = 800, 15


def make_view():
    a = 0.2 * m
    s = System(medium="air")
    s.add(PointCharge(20 * pC, at=(-a, 0, 0), name="Q1"))
    s.add(PointCharge(20 * pC, at=(a, 0, 0), name="Q2"))
    q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * a, 0), name="Q3"))
    return s.view().field_lines().forces(on=q3)


def main() -> None:
    GIF.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        video = make_view().render(Path(tmp) / "view.mp4", quality="high")
        # few colours and no dithering: thin lines on black stay clean and the file small
        filters = (f"fps={FPS},scale={WIDTH}:-1:flags=lanczos,split[a][b];"
                   "[a]palettegen=max_colors=64[p];[b][p]paletteuse=dither=none")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video),
                        "-filter_complex", filters, str(GIF)], check=True)
    print(f"{GIF.relative_to(ROOT)}  ({GIF.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
