"""TinyTeX is found without PATH (project-setup spec: TinyTeX is found without PATH)."""

import os
from pathlib import Path

import pytest

from fieldlab import tinytex


def make_tinytex(folder: Path, *, prepared: bool) -> Path:
    """A fake TinyTeX in ``folder``; ``prepared`` adds what the installer adds. Returns bin/*."""
    programs = folder / "bin" / "x86_64-linux"
    programs.mkdir(parents=True)
    (programs / "latex").touch()
    if prepared:
        (programs / "dvisvgm").touch()
        cls = folder / tinytex.STANDALONE
        cls.parent.mkdir(parents=True)
        cls.touch()
    return programs


@pytest.fixture
def path(monkeypatch):
    monkeypatch.setenv("PATH", "/usr/bin")
    return lambda: os.environ["PATH"].split(os.pathsep)


def test_prepared_tinytex_goes_first_on_path_once(tmp_path, path):
    programs = make_tinytex(tmp_path / "TinyTeX", prepared=True)
    for _ in range(2):
        assert tinytex.use_tinytex([tmp_path / "none", tmp_path / "TinyTeX"]) == programs
    assert path() == [str(programs), "/usr/bin"]


def test_tinytex_made_for_something_else_is_left_alone(tmp_path, path):
    make_tinytex(tmp_path / "TinyTeX", prepared=False)
    assert tinytex.use_tinytex([tmp_path / "TinyTeX"]) is None
    assert path() == ["/usr/bin"]


def test_no_tinytex(tmp_path, path):
    assert tinytex.use_tinytex([tmp_path / "TinyTeX"]) is None
    assert path() == ["/usr/bin"]


def test_default_folders():
    home = Path("/h")
    assert tinytex.default_folders("linux", {}, home) == [home / ".TinyTeX"]
    assert tinytex.default_folders("darwin", {}, home) == [home / "Library" / "TinyTeX"]
    env = {"APPDATA": "/roaming", "ProgramData": "/programdata"}
    assert tinytex.default_folders("win32", env, home) == [
        Path("/roaming/TinyTeX"), Path("/programdata/TinyTeX")]
