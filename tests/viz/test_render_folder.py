"""LaTeX works in a folder whose name it can read, whatever the user is called on Windows."""

import tempfile
from pathlib import Path

import pytest

from fieldlab import PointCharge, System
from fieldlab.viz import temporary_root


@pytest.mark.viz
def test_render_with_a_tilde_in_the_temporary_folder(tmp_path, monkeypatch):
    """Windows gives TEMP as C:\\Users\\RUNNER~1\\... for a long user name; to LaTeX ~ is a space.

    A link stands in for the short name: both lead to the folder under its full name.
    """
    (tmp_path / "runner admin").mkdir()
    try:
        (tmp_path / "RUNNER~1").symlink_to(tmp_path / "runner admin", target_is_directory=True)
    except OSError:
        pytest.skip("links are not allowed here")
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "RUNNER~1"))
    s = System(medium="air")
    s.add(PointCharge(1e-12, at=(0, 0, 0), name="Q1"))
    picture = s.view().render(tmp_path / "picture.png", quality="low")
    assert picture.stat().st_size > 0


def test_user_name_with_serbian_letters_on_windows(tmp_path, monkeypatch):
    folder = tmp_path / "Đorđe"
    folder.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(folder))
    assert temporary_root("win32", {"ProgramData": "/ProgramData"}) == Path("/ProgramData")
    assert temporary_root("win32", {}) == folder.resolve()
    assert temporary_root("linux", {}) == folder.resolve()


def test_ordinary_user_name_on_windows(tmp_path, monkeypatch):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    assert temporary_root("win32", {"ProgramData": "/ProgramData"}) == tmp_path.resolve()
