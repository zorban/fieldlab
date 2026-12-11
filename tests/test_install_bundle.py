"""The installers and the bundle for students (project-setup spec).

The installers themselves are run on real systems by .github/workflows/install.yml; here are the
rules that are easy to break while editing them.
"""

import importlib.util
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
INSTALL = ROOT / "install"
SH = INSTALL / "install.sh"
PS1 = INSTALL / "install.ps1"
BAT = INSTALL / "install.bat"


@pytest.mark.skipif(shutil.which("bash") is None, reason="bash is not installed")
def test_shell_script_has_valid_syntax():
    subprocess.run(["bash", "-n", str(SH)], check=True)


@pytest.mark.parametrize("path", [PS1, BAT], ids=lambda p: p.name)
def test_windows_scripts_are_ascii(path):
    """Windows PowerShell 5.1 and cmd read them in the local code page (design D4)."""
    path.read_bytes().decode("ascii")


def test_both_installers_install_the_same():
    sh, ps1 = SH.read_text(encoding="utf-8"), PS1.read_text(encoding="utf-8")
    tex_sh = re.search(r'^TEX_PACKAGES="(.+)"', sh, re.M).group(1).split()
    tex_ps1 = re.findall(r"'([\w-]+)'", re.search(r"^\$TexPackages = (.+)$", ps1, re.M).group(1))
    assert tex_sh == tex_ps1
    for text in ('requires-python = ">=3.13,<3.14"', 'python-preference = "only-managed"',
                 "fieldlab/archive/refs/heads/main.zip", "fieldlab.start", "fieldlab.doctor",
                 "fieldlab.viz.hello", "ipython"):
        assert text in sh and text in ps1, text


def test_pycairo_for_macos_is_the_one_the_installer_asks_for():
    """Without it a Mac would have to compile pycairo, which needs Homebrew (design D6)."""
    sh = SH.read_text(encoding="utf-8")
    start = re.search(r'^PYCAIRO="(\S+)"', sh, re.M).group(1)
    asked = {start + end for end in re.findall(r'PYCAIRO="\$\{PYCAIRO\}(\S+)"', sh)}
    assert len(asked) == 2
    assert asked == {p.name for p in (INSTALL / "wheels").iterdir()}
    assert "brew" not in re.sub(r"#.*", "", sh).lower()
    builder = (ROOT / "scripts" / "build_pycairo_macos.sh").read_text(encoding="utf-8")
    version = re.search(r'^PYCAIRO="(\S+)"', builder, re.M).group(1)
    assert start.startswith(f"pycairo-{version}-cp313-")


@pytest.mark.slow
@pytest.mark.skipif(shutil.which("uv") is None, reason="uv is not installed")
def test_bundle(tmp_path):
    spec = importlib.util.spec_from_file_location("bundle", ROOT / "scripts" / "student_bundle.py")
    bundle = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bundle)
    with zipfile.ZipFile(bundle.write_bundle(tmp_path / "b.zip")) as z:
        names = {name.removeprefix("fieldlab-install/") for name in z.namelist()}
        (wheel,) = [name for name in names if name.startswith("fieldlab-")]
        files = {p.relative_to(INSTALL).as_posix() for p in INSTALL.rglob("*") if p.is_file()}
        assert names == {wheel} | files
        z.extractall(tmp_path)
    folder = tmp_path / "fieldlab-install"
    assert b"\r\n" in (folder / BAT.name).read_bytes()
    assert b"\r" not in (folder / SH.name).read_bytes()
    assert (folder / "README.txt").read_bytes().startswith(b"\xef\xbb\xbf")
    with zipfile.ZipFile(folder / wheel) as z:
        examples = {n for n in z.namelist() if n.startswith("fieldlab/examples/")}
    assert examples == {f"fieldlab/examples/{p.name}" for p in (ROOT / "examples").glob("*.py")}
