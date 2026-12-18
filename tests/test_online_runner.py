"""web/runner.py, which runs programs on the page, in ordinary Python (fieldlab-online D3)."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

from fieldlab import settings

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def run(monkeypatch):
    pytest.importorskip("contourpy")
    monkeypatch.setitem(sys.modules, "manim", None)
    spec = importlib.util.spec_from_file_location("page_runner", ROOT / "web" / "runner.py")
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)

    def run(source):
        messages = []
        runner.run(source, lambda text: messages.append(json.loads(text)))
        assert messages[-1] == {"type": "done"}
        return messages[:-1]

    run.limit = runner.OUTPUT_LIMIT
    limit = settings.formula_time_limit
    yield run
    settings.formula_time_limit = limit


def printed(messages):
    return "".join(m["text"] for m in messages if m["type"] == "out")


def error(messages):
    (found,) = [m for m in messages if m["type"] == "error"]
    return found


def test_the_first_program_prints_and_shows(run):
    messages = run((ROOT / "web" / "first_program.py").read_text(encoding="utf-8"))
    assert printed(messages) == "F = (0, -8.04e-11, 0) N\n"
    (view,) = [m["view"] for m in messages if m["type"] == "view"]
    assert view["mode"] == "3d" and len(view["legend"]["rows"]) == 2


def test_a_program_is_the_main_script(run):
    main = sys.modules["__main__"]
    assert printed(run("if __name__ == '__main__': print(__file__)")) == "program.py\n"
    assert sys.modules["__main__"] is main


def test_each_run_starts_clean(run):
    run("import fieldlab\na = 1\nfieldlab.settings.theme = 'print'")
    assert error(run("print(a)"))["name"] == "NameError"
    assert printed(run("import fieldlab\nprint(fieldlab.settings.theme)")) == "screen\n"


def test_an_error_names_the_line_and_hides_the_library(run):
    messages = run("from fieldlab import System\nprint('pre')\n\nSystem().view()\n")
    assert printed(messages) == "pre\n"
    found = error(messages)
    assert (found["name"], found["line"]) == ("InvalidInputError", 4)
    assert found["text"] == "System().view()" and "no sources to draw" in found["message"]
    assert "view.py" not in found["message"]
    assert "view.py" in found["full"] and "runner.py" not in found["full"]


def test_an_error_inside_a_function_names_the_inner_line(run):
    found = error(run("def f():\n    return 1 / 0\n\nf()\n"))
    assert (found["line"], found["text"], found["message"]) == (2, "return 1 / 0",
                                                                "division by zero")


def test_a_syntax_error_runs_nothing(run):
    messages = run("print('a')\nprint((1)\n")
    found = error(messages)
    assert (found["name"], found["line"]) == ("SyntaxError", 2) and printed(messages) == ""


def test_a_video_is_refused_after_the_results(run):
    messages = run("from fieldlab import PointCharge, System\ns = System()\n"
                   "s.add(PointCharge(1e-9))\nprint('rezultat')\ns.view().render('slika.mp4')")
    assert printed(messages) == "rezultat\n"
    assert "docs/instalacija.md" in error(messages)["message"]


def test_long_output_is_cut(run):
    messages = run("for i in range(40000): print('abcd')")
    assert len(printed(messages)) == run.limit
    assert [m for m in messages if m["type"] == "limit"] == [
        {"type": "limit", "characters": run.limit}]


def test_warnings_are_shown_in_every_run(run):
    source = "import warnings\nfrom fieldlab import FieldLabWarning\n\n" \
             "warnings.warn('pazi', FieldLabWarning)\n"
    for _ in range(2):
        assert [m for m in run(source) if m["type"] == "warning"] == [
            {"type": "warning", "name": "FieldLabWarning", "message": "pazi", "line": 4}]


def test_warnings_for_library_authors_are_not_shown(run):
    assert run("import warnings\nwarnings.warn('staro', DeprecationWarning)") == []


def test_exit_ends_a_program_without_an_error(run):
    assert run("print(1)\nexit()\nprint(2)") == [{"type": "out", "text": "1"},
                                                 {"type": "out", "text": "\n"}]


def test_input_explains_itself(run):
    assert "input() does not work" in error(run("a = input('a = ')"))["message"]
