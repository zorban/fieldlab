"""scripts/online_site.py builds a complete site (fieldlab-online design D8)."""

import importlib.util
import json
import re
import shutil
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

pytestmark = pytest.mark.skipif(shutil.which("uv") is None, reason="uv builds the wheel")


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    spec = importlib.util.spec_from_file_location("online_site", ROOT / "scripts/online_site.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.build(tmp_path_factory.mktemp("site") / "online")


@pytest.fixture(scope="module")
def assets(site):
    (folder,) = site.glob("assets-*")
    return folder


def test_the_wheel_and_the_examples_are_this_checkouts(assets):
    data = json.loads((assets / "site.json").read_text(encoding="utf-8"))
    with zipfile.ZipFile(assets / data["wheel"]) as wheel:
        assert "fieldlab/viz/online.py" in wheel.namelist()
    assert data["version"] in data["wheel"]
    names = [p.stem for p in sorted((ROOT / "examples").glob("zadatak_*.py"))]
    assert [e["id"] for e in data["examples"]] == names
    first = data["examples"][0]
    assert first["title"] == "Zadatak 4, glava 1 (Kulonov zakon): sila na treće naelektrisanje"
    assert first["source"] == (ROOT / "examples/zadatak_004.py").read_text(encoding="utf-8")


def test_every_local_file_the_page_names_exists(site, assets):
    page = (site / "index.html").read_text(encoding="utf-8")
    local = [a for a in re.findall(r'(?:src|href)="([^"]+)"', page) if "://" not in a]
    assert len(local) >= 4 and all((site / a).is_file() for a in local)
    for script in assets.glob("*.js"):
        for name in re.findall(r'(?:from|new URL\()\s*"(\./[^"]+)"', script.read_text("utf-8")):
            assert (assets / name).is_file(), f"{script.name} uses {name}"
    for font in re.findall(r"url\(([^)]+)\)", (assets / "vendor/katex.css").read_text("utf-8")):
        assert (assets / "vendor" / font).is_file()


def test_links_to_the_repository_point_to_files_in_it():
    text = "".join(p.read_text(encoding="utf-8") for p in [*(ROOT / "web").glob("*.*ml"),
                                                           *(ROOT / "web").glob("*.js")])
    names = re.findall(r"github\.com/zorban/fieldlab/blob/main/([\w/.]+)", text)
    assert names and all((ROOT / name).is_file() for name in names)
