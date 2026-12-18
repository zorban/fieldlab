"""Running programs on the page: output, errors, stopping, examples and the kept program."""

import contextlib
import importlib.util
import io
import re

import pytest

from .conftest import ROOT, from_cache

EXAMPLES = sorted(p.stem for p in (ROOT / "examples").glob("zadatak_*.py"))

PRINTED = "text => document.querySelector('#output').innerText.includes(text)"


def source(name):
    return (ROOT / "examples" / f"{name}.py").read_text(encoding="utf-8")


def marked(page):
    return page.tab.evaluate("() => document.querySelector('.cm-errorLine')?.textContent ?? null")


# -- results --------------------------------------------------------------------------------------
def test_the_readmes_first_program(page):
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    program = re.search(r"## First program.*?```python\n(.*?)```", readme, re.DOTALL).group(1)
    assert page.run(program).strip() == "F = (0, -8.04e-11, 0) N"
    names = [la["tex"] for la in page.picture["labels"] if la["role"] in ("name", "force")]
    assert sorted(names) == ["Q_{1}", "Q_{2}", "Q_{3}", r"\vec F_{Q_{3}}"]


@pytest.mark.parametrize("name", EXAMPLES)
def test_examples_print_what_they_print_on_a_computer(page, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "examples" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    made = module.make_system()
    made = made if isinstance(made, tuple) else (made,)
    expected = io.StringIO()
    with contextlib.redirect_stdout(expected):
        for label, result in module.results(*made).items():
            print(f"{label}: {result}")
    page.requests.clear()
    assert page.run(source(name)).strip() == expected.getvalue().strip()
    assert page.requests == []          # nothing leaves the browser


def test_a_formula_that_needs_an_integral(page):
    out = page.run("from fieldlab import *\nfrom fieldlab.coords import r\n"
                   "from fieldlab.units import nC, cm, m\n"
                   "a = Param('a', 10*cm)\nrho0 = Param('rho0', 1*nC/m**3)\n"
                   "s = System()\ns.add(Ball(a, rho=rho0*r/a))\nprint(s.V(at=(2*a, 0, 0)))")
    assert "no closed form" not in out and "a" in out.split("=")[1]


def test_each_run_starts_clean(page):
    page.run("a = 1\nimport fieldlab\nfieldlab.settings.theme = 'print'")
    assert "NameError" in page.run("print(a)")
    page.run(source("zadatak_004"))
    assert page.tab.evaluate("() => fieldlab.stage.current.view.background") == "#000000"


def test_ctrl_enter_runs(page):
    page.write("print('prečica')")
    page.tab.click(".cm-content")
    page.tab.keyboard.press("Control+Enter")
    page.tab.wait_for_function(PRINTED, arg="prečica")
    page.state("ready")


# -- errors ---------------------------------------------------------------------------------------
def test_an_error_names_the_students_line(page):
    out = page.run("from fieldlab import System\nprint('pre')\n\nSystem().view()\n")
    assert out.startswith("pre") and "Greška u redu 4: System().view()" in out
    assert "no sources to draw" in out and "view.py" not in out
    assert marked(page) == "System().view()"
    page.tab.click("#output summary")
    assert "view.py" in page.output


def test_a_syntax_error_runs_nothing(page):
    out = page.run("print('a')\nprint((1)\n")
    assert "Greška u redu 2" in out and "SyntaxError" in out and not out.startswith("a")


def test_a_video_points_to_the_guide(page):
    out = page.run("from fieldlab import PointCharge, System\ns = System()\n"
                   "s.add(PointCharge(1e-9))\nprint('rezultat')\ns.view().render('slika.mp4')")
    assert out.startswith("rezultat")
    assert page.tab.get_attribute("#output .error a", "href").endswith("docs/instalacija.md")


def test_text_is_never_taken_for_html(page):
    page.run("print('<img src=x onerror=alert(1)>')\nraise ValueError('<b>x</b>')")
    assert page.tab.locator("#output img, #output b").count() == 0


# -- stopping -------------------------------------------------------------------------------------
def test_an_endless_loop_can_be_stopped(page):
    page.start("print('početak')\nwhile True: print(1)")
    page.tab.wait_for_selector("#output .limit", timeout=60_000)        # 100 000 characters
    assert page.tab.evaluate("() => 1 + 1") == 2                        # the page responds
    page.tab.click("#stop")
    assert page.output.startswith("početak") and "zaustavljen" in page.output
    printed = page.tab.evaluate("() => [...document.querySelectorAll('#output .printed')]"
                                ".map(e => e.textContent).join('').length")
    assert 99_000 < printed <= 100_000
    assert page.run("print('radi')").strip() == "radi"


# -- examples and the kept program ----------------------------------------------------------------
def test_opening_an_example_and_getting_the_own_program_back(page):
    page.write("print('moj')")
    page.tab.select_option("#examples", "zadatak_027")
    assert page.program == source("zadatak_027")
    assert "Polje na osi" in page.run() and page.picture["mode"] == "plane"
    page.tab.click("#back")
    assert page.program == "print('moj')"
    assert page.tab.is_hidden("#back")


def test_every_example_is_in_the_menu(page):
    values = page.tab.eval_on_selector_all("#examples option", "all => all.map(o => o.value)")
    assert values == ["", "first", *EXAMPLES]


# -- a page of one's own --------------------------------------------------------------------------
def test_the_program_is_there_on_the_next_visit(new_page):
    page = new_page()
    page.tab.wait_for_function("() => globalThis.fieldlab?.editor.text.includes('PointCharge')")
    page.write("print('sutra')")
    page.tab.close()
    page.open()
    page.tab.wait_for_function("() => globalThis.fieldlab")
    assert page.program == "print('sutra')"
    assert page.context.cookies() == []


def test_run_while_python_is_loading(new_page):
    page = new_page()
    page.tab.wait_for_function("() => globalThis.fieldlab?.editor.text")
    page.start("print('čekao')")
    assert "čeka" in page.tab.inner_text("#status") and page.tab.is_enabled("#stop")
    page.tab.wait_for_function(PRINTED, arg="čekao", timeout=120_000)


def test_failed_loading_can_be_tried_again(new_page):
    online = {"on": False}
    page = new_page(pyodide=lambda route: from_cache(route) if online["on"] else route.abort())
    page.tab.wait_for_function("() => globalThis.fieldlab?.editor.text")
    page.write("print('sačuvan')")
    page.state("failed")
    assert "nije mogao da se učita" in page.tab.inner_text("#status")
    online["on"] = True
    page.tab.click("#retry")
    page.state("ready")
    assert page.run().strip() == "sačuvan"


def test_an_old_browser_is_told(new_page, site):
    page = new_page()
    page.tab.add_init_script("delete globalThis.TransformStream")
    page.tab.reload()
    page.tab.wait_for_selector("#unsupported", state="visible")
    assert "docs/instalacija.md" in page.tab.get_attribute("#unsupported a", "href")


def test_on_a_phone_nothing_is_wider_than_the_screen(new_page):
    page = new_page(viewport={"width": 390, "height": 844}, has_touch=True)
    page.run(source("zadatak_028"))
    assert page.tab.evaluate("() => document.documentElement.scrollWidth") <= 390
    tops = [page.tab.locator(s).bounding_box()["y"] for s in ("#run", "#output", "#stage",
                                                              "#controls")]
    assert tops == sorted(tops)
    assert page.tab.locator("#legend-below .legend").is_visible()
