# Tasks

## 1. LaTeX in the book's notation

- [x] 1.1 Symbols and decimal numbers in `_LatexPrinter` (D5): prime, subscripts, Greek letters, upright long names, 6 digits; verify with tests in `tests/test_printing.py` for `Q_prime` and its square, `rho_s`, `rho0`, `Q1`, `width`, `xbar`, 0.19245008972 and 2e-9
- [x] 1.2 `_print_Mul` with the order and spacing of D5, and conditions turned as in the text; verify with tests for `√2·Q/(16·π·ε₀·a²)`, a negative product, a sum in a product, two numbers side by side and the ball's `|x| ≤ a`
- [x] 1.3 A test that no factor or sign is lost: for every formula of the five examples and one of each kind of source, the product printer's numerator and denominator multiply back to the formula, checked by value at the parameters' values
  - Result: stronger than planned: `tests/test_latex_read_back.py` reads the whole LaTeX back and works it out.
- [x] 1.4 The LaTeX form of a whole result (D4), used by `_repr_latex_`; verify with tests in `tests/test_results.py` for a number, a formula with a number, a `Var` result with its unit, the "no closed form" note, and 8.99 without `· 10⁰`

## 2. Finding results in the output

- [x] 2.1 The `on_text` hook in `results.py` (D1), called by `str`, `format` and f-strings but not by `repr`; verify with tests, also that nothing is called and the text is unchanged when it is not set
- [x] 2.2 `web/runner.py` sends `formula` messages (D1 to D3) and always removes the hook at the end; verify with tests in `tests/test_online_runner.py`: a labelled f-string, two results in one line, `V` inside `V/m`, a cut string, a list of results, text stored and printed later, the limits of 200 and 2000, the character limit, an exception while making LaTeX, and that the joined texts equal what the program prints on a computer

## 3. The page

- [x] 3.1 Move the output from `page.js` to `web/output.js` with no change in behaviour (D6); verify the existing `tests/online/test_programs.py` passes unchanged
- [x] 3.2 Show formulas in order with the text, with a fallback to text and the fonts loaded at the start (D6, D9); the test page's `output` reads each formula as its `data-text`; browser tests: problem 28 has fractions, the five examples' text equals the computer's and no request is made, 5000 results in a loop keep their order and the page responds, and broken TeX is shown as text
- [x] 3.3 Look of formulas in the light and dark theme, and wide ones that scroll (D7); a browser test at 390 pixels that problem 28's formula scrolls and the page does not, and a look at pictures of the five examples' output, with what was changed noted here
  - Result: changed after looking at the pictures: factors side by side without thin spaces, full-size fractions in piecewise formulas, formulas on the baseline of their label, and the number below a formula that does not fit in one line (spec, D5 and D7 updated). Both themes are fine as they were.
- [x] 3.4 Copying (D8); browser tests for a whole line, a selection that starts inside a formula, one inside a single formula, and text without formulas

## 4. Release

- [x] 4.1 Version 0.12.0.dev0 in `pyproject.toml` and `uv.lock`, and the idea in `docs/backlog.md` as done with a link to this change; verify `uv lock --check` passes and the link opens
- [x] 4.2 `uv run pytest`, `uv run pytest -m slow`, `uv run pytest tests/online` in Chromium and Firefox, `uv run ruff check` and `openspec validate formulas-online --strict` all pass
  - Result: all pass in Chromium and Firefox. WebKit does not start on this computer, so it is tested by `online.yml` when the change is pushed.
- [x] 4.4 Typeset sympy expressions (D10), found in 4.3: problem 27 showed `[-sqrt(2)*a/2, sqrt(2)*a/2]`; verify with tests in `tests/test_online_runner.py` for lists, names alone, parts of other expressions and sympy left as it was, and a browser test of problem 27
- [ ] 4.3 After the page is published, the user looks at the results of problems 27 and 28 on a computer and on a phone; note any problem here
