"""Write the zip that students get: installers, instructions, FieldLab, and pycairo for macOS.

    uv run python scripts/student_bundle.py        # dist/fieldlab-install.zip

Nothing in it needs access to the repository, so it can be handed out while that is private.
"""

from __future__ import annotations

import argparse
import subprocess
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTALL = ROOT / "install"
FOLDER = "fieldlab-install"


def file_content(path: Path) -> bytes:
    """The file as its platform needs it: CRLF on Windows, and a BOM so Notepad shows š and č."""
    text = path.read_text(encoding="utf-8")
    if path.suffix in {".bat", ".ps1", ".txt"}:
        text = text.replace("\n", "\r\n")
    return text.encode("utf-8-sig" if path.suffix == ".txt" else "utf-8")


def write_bundle(target: Path) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    with (
        tempfile.TemporaryDirectory() as tmp,
        zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as bundle,
    ):
        build = ["uv", "build", "--quiet", "--wheel", "--out-dir", tmp]
        subprocess.run(build, cwd=ROOT, check=True)
        (wheel,) = Path(tmp).glob("fieldlab-*.whl")
        bundle.write(wheel, f"{FOLDER}/{wheel.name}")
        for path in sorted((INSTALL / "wheels").glob("*.whl")):
            bundle.write(path, f"{FOLDER}/wheels/{path.name}")
        for path in sorted(p for p in INSTALL.iterdir() if p.is_file()):
            info = zipfile.ZipInfo.from_file(path, f"{FOLDER}/{path.name}")
            info.external_attr = (0o755 if path.suffix == ".sh" else 0o644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            bundle.writestr(info, file_content(path))
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description="Write the zip with the installers for students.")
    parser.add_argument("target", nargs="?", type=Path, default=ROOT / "dist" / f"{FOLDER}.zip")
    print(write_bundle(parser.parse_args().target.resolve()))


if __name__ == "__main__":
    main()
