"""web/runner.py, which runs programs on the page, in ordinary Python (fieldlab-online D3)."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

from fieldlab import results, settings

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

    run.limit, run.formulas = runner.OUTPUT_LIMIT, runner.FORMULA_LIMIT
    limit = settings.formula_time_limit
    yield run
    settings.formula_time_limit = limit


def printed(messages):
    return "".join(m["text"] for m in messages if m["type"] in ("out", "formula"))


def pieces(messages):
    """Printed text as it is, and the texts of formulas in a tuple."""
    return [(m["text"],) if m["type"] == "formula" else m["text"] for m in messages]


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


# -- results as formulas --------------------------------------------------------------------------
SETUP = """from fieldlab import Param, PointCharge, System, Var
Q, r = Param("Q", 1e-9), Param("r", 1)
s = System()
s.add(PointCharge(Q))
V, E = s.V(at=(r, 0, 0)), s.E(at=(r, 0, 0)).x
"""
V = "V = Q/(4·π·ε₀·r) = 8.99e+00 V"
E = "E_x = Q/(4·π·ε₀·r^2) = 8.99e+00 V/m"


def test_a_result_in_a_labelled_line_is_a_formula(run):
    (label, formula, end) = run(SETUP + "print(f'Potencijal: {V}')")
    assert label == {"type": "out", "text": "Potencijal: "} and end["text"] == "\n"
    assert formula == {"type": "formula", "text": V,
                       "tex": r"{V = \frac{Q}{4 \pi \varepsilon_{0} r}} = {8.99\,\mathrm{V}}"}


@pytest.mark.parametrize("program, expected", [
    ("print(V)", [(V,), "\n"]),
    ("print('a', V, 'b')", ["a", " ", (V,), " ", "b", "\n"]),
    ("print(f'{V}; {E}')", [(V,), "; ", (E,), "\n"]),
    ("print(f'{V}, {V}')", [(V,), ", ", (V,), "\n"]),
    ("lines = [str(E), str(V)]\nprint('\\n'.join(lines))", [(E,), "\n", (V,), "\n"]),
    ("print(len(str(V)), str(V)[:5])", [str(len(V)), " ", V[:5], "\n"]),
    ("print(str(V).replace('Q', 'q'))", [V.replace("Q", "q"), "\n"]),
    ("print([V])", [f"[<ScalarResult {V}>]", "\n"]),
    ("print(f'{V}olt')", [f"{V}olt", "\n"]),
    ("import sys\nprint(V, file=sys.stderr)", [(V,), "\n"]),
])
def test_which_text_is_a_formula(run, program, expected):
    assert pieces(run(SETUP + program)) == expected


def test_a_result_is_not_found_inside_another(run):
    # "V = 1.00e+00 V" begins the second line too
    out = run("from fieldlab import ScalarResult\nV = ScalarResult('V', 'V', 1.0)\n"
              "print(V)\nprint('V = 1.00e+00 V/m')\nprint('UV = 1.00e+00 V')")
    assert pieces(out) == [("V = 1.00e+00 V",), "\n", "V = 1.00e+00 V/m", "\n", "UV = 1.00e+00 V",
                           "\n"]


SYMPY = """import sympy
from sympy import sqrt, symbols
a, x = symbols("a x", positive=True)
"""


@pytest.mark.parametrize("program, expected", [
    ("print(sympy.solve(x**2 - a**2/2, x))", ["[", ("sqrt(2)*a/2",), "]", "\n"]),
    ("print(f'z: {[-sqrt(2)*a/2, sqrt(2)*a/2]}')",
     ["z: [", ("-sqrt(2)*a/2",), ", ", ("sqrt(2)*a/2",), "]", "\n"]),
    ("print(a/2)", [("a/2",), "\n"]),
    ("print(f'x = {a/2} m, {sqrt(2)/2}')",
     ["x = ", ("a/2",), " m, ", ("sqrt(2)/2",), "\n"]),
    ("print(f'{sqrt(2)/2:.3f}')", ["0.707", "\n"]),
    # a name or a number alone only in a list, and only in the text it was made for
    ("print([0*a, -a, a])", ["[", ("0",), ", ", ("-a",), ", ", ("a",), "]", "\n"]),
    ("print([{x: a}])", ["[{", ("x",), ": ", ("a",), "}]", "\n"]),
    ("print([a])\nprint('(a, 0)')", ["[", ("a",), "]", "\n", "(a, 0)", "\n"]),
    ("print(a, 'i', x)", ["a", " ", "i", " ", "x", "\n"]),
    # a part of something else
    ("print(x + 1)\nprint('2*x + 1')", [("x + 1",), "\n", "2*x + 1", "\n"]),
    ("print(5*x)\nprint('2.5*x')", [("5*x",), "\n", "2.5*x", "\n"]),
    ("print(f'{a + x}/2')", ["a + x/2", "\n"]),
])
def test_which_sympy_text_is_a_formula(run, program, expected):
    assert pieces(run(SYMPY + program)) == expected


def test_a_sympy_expression_is_typeset_like_a_result(run):
    out = run("from fieldlab import Param, sqrt\nimport sympy\nQ = Param('Q_prime', 1e-9)\n"
              "print(sympy.sqrt(2)*Q.expr/2)")
    assert out[0] == {"type": "formula", "text": "sqrt(2)*Q_prime/2",
                      "tex": r"\frac{\sqrt{2} Q'}{2}"}


def test_sympy_is_left_as_it_was(run):
    import sympy
    run(SYMPY + "print(a/2)\n1 / 0")
    assert not {"__str__", "__repr__"} & set(vars(sympy.Basic))


def test_a_line_in_words_stays_text(run):
    out = run("from fieldlab import ScalarResult\n"
              "print(ScalarResult('V', 'V', None, variables=('x',), numeric_only=True))")
    assert [m["type"] for m in out] == ["out", "out"] and "evaluate it with" in printed(out)


def test_only_the_first_results_are_formulas(run):
    out = run(SETUP + "for i in range(1500): print(i, s.V(at=(i + 1, 0, 0)))")
    shown = [m for m in out if m["type"] == "formula"]
    assert len(shown) == run.formulas
    lines = printed(out).splitlines()
    assert len(lines) == 1500 and [int(line.split()[0]) for line in lines] == list(range(1500))
    assert shown[-1]["text"] in lines[run.formulas - 1]


def test_results_that_are_never_printed_do_not_pile_up(run):
    out = run(SETUP + "first = str(V)\nfor i in range(1200): str(s.V(at=(i + 2, 0, 0)))\n"
              "print(first)\nprint(V)")
    assert pieces(out) == [V, "\n", (V,), "\n"]


def test_a_very_long_formula_stays_text(run):
    out = run(SETUP + "x = Var('x')\nfor i in range(1, 41): s.add(PointCharge(Q, at=(0, i*r, 0)))\n"
              "print(s.V(at=(x, 0, 0)))")
    assert [m["type"] for m in out] == ["out", "out"] and len(printed(out)) > 1000


def test_a_result_cut_by_the_limit_stays_text(run):
    out = run(SETUP + f"print('a' * {run.limit - 10}, end='')\nprint(V)")
    assert [m["type"] for m in out] == ["out", "out", "limit"]
    assert printed(out).endswith("a" + V[:10])


def test_trouble_with_latex_leaves_the_text(run, monkeypatch):
    monkeypatch.setattr(results.ScalarResult, "full_latex", lambda self: 1 / 0)
    assert pieces(run(SETUP + "print(V)\nprint('dalje')")) == [V, "\n", "dalje", "\n"]


def test_nobody_listens_after_a_run(run):
    run(SETUP + "print(V)")
    assert results.on_text is None
    run("1 / 0")
    assert results.on_text is None


@pytest.mark.parametrize("path", sorted((ROOT / "examples").glob("zadatak_*.py")),
                         ids=lambda path: path.stem)
def test_examples_print_the_same_text_with_formulas(run, path, capsys):
    out = run(path.read_text(encoding="utf-8"))
    module_spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    made = module.make_system()
    for label, result in module.results(*(made if isinstance(made, tuple) else (made,))).items():
        print(f"{label}: {result}")
    assert printed(out) == capsys.readouterr().out
    assert any(m["type"] == "formula" for m in out)
