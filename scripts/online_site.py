"""Build the web page FieldLab online into dist/online/, or serve it on this computer.

    uv run python scripts/online_site.py            # build
    uv run python scripts/online_site.py --serve    # build and serve at http://localhost:8010

The site is web/ with FieldLab's wheel and the gallery's programs from this checkout. Any web server
can host it. Everything but index.html is in a folder named after its content, so a browser never
mixes the files of two versions.
"""

from __future__ import annotations

import argparse
import ast
import functools
import hashlib
import http.server
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"


def examples() -> list[dict]:
    """The gallery's programs, each with the first line of its docstring as the title."""
    found = []
    for path in sorted((ROOT / "examples").glob("zadatak_*.py")):
        source = path.read_text(encoding="utf-8")
        title = ast.get_docstring(ast.parse(source)).splitlines()[0].rstrip(".")
        found.append({"id": path.stem, "title": title, "source": source})
    return found


def build(target: Path) -> Path:
    """Write the site to ``target``, replacing what is there."""
    with tempfile.TemporaryDirectory() as tmp:
        assets = Path(tmp) / "assets"
        shutil.copytree(WEB, assets, ignore=shutil.ignore_patterns("index.html", "__pycache__"))
        subprocess.run(["uv", "build", "--quiet", "--wheel", "--out-dir", tmp], cwd=ROOT,
                       check=True)
        (wheel,) = Path(tmp).glob("fieldlab-*.whl")
        shutil.copy(wheel, assets)
        first = (WEB / "first_program.py").read_text(encoding="utf-8")
        site = {"version": wheel.name.split("-")[1], "wheel": wheel.name, "first": first,
                "examples": examples()}
        (assets / "site.json").write_text(json.dumps(site, ensure_ascii=False), encoding="utf-8")

        content = hashlib.sha256()
        for path in sorted(p for p in assets.rglob("*") if p.is_file()):
            content.update(str(path.relative_to(assets)).encode() + path.read_bytes())
        folder = f"assets-{content.hexdigest()[:10]}"
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(assets, target / folder)
    page = (WEB / "index.html").read_text(encoding="utf-8").replace("assets/", f"{folder}/")
    (target / "index.html").write_text(page, encoding="utf-8")
    return target


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,  # noqa: RUF012
                      ".js": "text/javascript", ".woff2": "font/woff2"}

    def log_message(self, *args):
        pass


def server(folder: Path, port: int = 0) -> http.server.ThreadingHTTPServer:
    """A server for the built site on this computer only (port 0: any free one)."""
    handler = functools.partial(Handler, directory=str(folder))
    return http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the web page FieldLab online.")
    parser.add_argument("target", nargs="?", type=Path, default=ROOT / "dist" / "online")
    parser.add_argument("--serve", action="store_true", help="serve it at http://localhost:8010")
    args = parser.parse_args()
    print(build(args.target.resolve()))
    if args.serve:
        print("http://localhost:8010  (Ctrl+C stops it)")
        try:
            server(args.target.resolve(), 8010).serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
