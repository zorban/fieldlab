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


# -- results as formulas --------------------------------------------------------------------------
FORMULAS = "#output .formula"
POTENTIAL = """from fieldlab import Param, PointCharge, System
Q, r = Param("Q", 1e-9), Param("r", 1)
s = System()
s.add(PointCharge(Q))
V = s.V(at=(r, 0, 0))
"""
V = "V = Q/(4·π·ε₀·r) = 8.99e+00 V"


def test_results_are_formulas(page):
    page.run(source("zadatak_028"))
    assert page.tab.locator(FORMULAS).count() == 3
    field = page.tab.locator(FORMULAS).first
    assert field.locator(".mfrac").count() == 2 and "V/m" in field.inner_text()
    # the label is still text, in front of the formula
    assert page.tab.evaluate("() => document.querySelector('#output pre').firstChild.data"
                             ) == "Polje u tački M(0, 0, z): "


def test_sympy_solutions_are_formulas(page):
    out = page.run(source("zadatak_027"))
    assert "Polje je najjače u z: [-sqrt(2)*a/2, sqrt(2)*a/2]" in out
    assert "sqrt(" not in page.tab.locator("#output").inner_text()
    assert page.tab.locator(FORMULAS).count() == 5


def test_only_results_and_expressions_are_formulas(page):
    out = page.run(POTENTIAL + "print(len(str(V)))\nprint(str(V)[:5])\nprint('a = 1')")
    assert out.split() == [str(len(V)), *V[:5].split(), "a", "=", "1"]
    assert page.tab.locator(FORMULAS).count() == 0


def test_many_results_keep_their_order_and_the_page_responds(page):
    page.start(POTENTIAL + "for i in range(5000): print(i, s.V(at=(i + 1, 0, 0)))")
    longest = page.tab.evaluate("""async () => {
        let longest = 0, before = performance.now();
        while (document.body.dataset.state === 'running') {
            await new Promise(done => setTimeout(done, 10));
            const now = performance.now();
            longest = Math.max(longest, now - before);
            before = now;
        }
        return longest;
    }""")
    assert longest < 1000       # ms without an answer
    assert page.tab.locator(FORMULAS).count() == 200
    lines = [line for line in page.output.splitlines() if " V = " in line]
    numbers = [int(line.split()[0]) for line in lines]
    assert numbers == list(range(len(numbers))) and len(numbers) > 2000


def test_what_katex_cannot_draw_is_text(page):
    out = page.run("from fieldlab import ScalarResult\n"
                   "before = ScalarResult.full_latex\n"
                   "ScalarResult.full_latex = lambda self: r'\\frac{'\n"
                   "print('pre', ScalarResult('V', 'V', 1.0), 'posle')\n"
                   "ScalarResult.full_latex = before")
    assert out.strip() == "pre V = 1.00e+00 V posle"
    assert page.tab.locator(FORMULAS).count() == 0


def test_a_number_goes_below_a_formula_that_fills_the_line(page):
    page.run(source("zadatak_009"))
    field, size = page.tab.locator(FORMULAS).nth(0), page.tab.locator(FORMULAS).nth(1)
    assert field.evaluate("one => one.scrollWidth <= one.clientWidth")      # nothing is hidden
    rows = "one => [...one.querySelectorAll('.katex-base')].map(e => e.offsetTop)"
    formula, number = field.evaluate(rows)
    assert number > formula
    assert size.evaluate("one => one.className") == "formula"       # this one fits


def test_a_wide_formula_scrolls_and_the_page_does_not(new_page):
    page = new_page(viewport={"width": 390, "height": 844}, has_touch=True)
    page.run(source("zadatak_028"))
    wide, small = page.tab.locator(FORMULAS).nth(0), page.tab.locator(FORMULAS).nth(1)
    scrolled = "one => { one.scrollLeft = 1000; return one.scrollLeft }"
    assert wide.evaluate(scrolled) > 0 and small.evaluate(scrolled) == 0
    assert page.tab.evaluate("() => document.documentElement.scrollWidth") <= 390
    assert page.tab.evaluate("() => { const box = document.querySelector('#output');"
                             " return box.scrollWidth - box.clientWidth }") == 0
    page.tab.set_viewport_size({"width": 1400, "height": 900})      # the phone is turned
    page.frames()
    assert wide.evaluate(scrolled) == 0


def copied(page, start, end):
    """What is copied when the selection goes from ``start`` to ``end``: JavaScript for a node and
    an offset in it."""
    return page.tab.evaluate(f"""() => {{
        const output = document.querySelector('#output');
        const formulas = [...output.querySelectorAll('.formula')];
        getSelection().setBaseAndExtent({start}, {end});
        const event = new ClipboardEvent('copy', {{clipboardData: new DataTransfer(),
                                                   bubbles: true, cancelable: true}});
        output.dispatchEvent(event);
        return event.defaultPrevented ? event.clipboardData.getData('text/plain') : null;
    }}""")


def test_formulas_are_copied_as_text(page):
    page.run(POTENTIAL + "print('prvi')\nprint(f'Potencijal: {V}')\nprint(V)\nprint('kraj')")
    everything = f"prvi\nPotencijal: {V}\n{V}\nkraj"
    assert copied(page, "output, 0", "output, output.childNodes.length").strip() == everything
    inside = "formulas[0].querySelector('.mfrac'), 0"
    assert copied(page, inside, "formulas[1], 0").startswith(f"{V}\n")     # from inside one
    assert copied(page, inside, "formulas[0].querySelector('.katex-html'), 1") == V
    text = "output.firstChild.firstChild"
    assert copied(page, f"{text}, 0", f"{text}, 4") is None     # the browser copies it by itself
    assert page.tab.locator(".copied").count() == 0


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
