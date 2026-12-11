"""Rendering works when the temporary folder's name is a Windows short name."""

import tempfile

import pytest

from fieldlab import PointCharge, System

pytestmark = pytest.mark.viz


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
