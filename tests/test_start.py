"""Starter files for a new project (project-setup spec: Starter files)."""

import runpy
from pathlib import Path

from fieldlab import start

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def test_new_folder_gets_a_program_and_the_examples(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert start.main() == 0
    out = capsys.readouterr().out
    assert "my_problem.py" in out
    names = {p.name for p in (tmp_path / "examples").iterdir()}
    assert names == {p.name for p in EXAMPLES.glob("zadatak_*.py")} != set()
    for name in names:
        assert (tmp_path / "examples" / name).read_text(encoding="utf-8") == (
            EXAMPLES / name).read_text(encoding="utf-8")


def test_existing_files_are_kept(tmp_path):
    start.write_starter_files(tmp_path)
    mine = tmp_path / "my_problem.py"
    mine.write_text("# moje", encoding="utf-8")
    (tmp_path / "examples" / "zadatak_004.py").unlink()
    assert start.write_starter_files(tmp_path) == [tmp_path / "examples" / "zadatak_004.py"]
    assert mine.read_text(encoding="utf-8") == "# moje"


def test_first_program_runs(tmp_path, monkeypatch, capsys):
    """It prints the force of problem 4 and opens the window (a stand-in here)."""
    from fieldlab.viz.view import View

    start.write_starter_files(tmp_path)
    windows = []
    monkeypatch.setattr("fieldlab.viz.view.require_manim", lambda: None)
    monkeypatch.setattr(View, "window", lambda self, **kwargs: windows.append(self))
    runpy.run_path(str(tmp_path / "my_problem.py"), run_name="__main__")
    assert capsys.readouterr().out == "Sila na Q3: F = (0, -8.04e-11, 0) N\n"
    assert len(windows) == 1
