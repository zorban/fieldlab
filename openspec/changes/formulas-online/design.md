# Design

## Context

See proposal.md for why. What shapes the approach:

- The examples print with `print(f"{label}: {result}")`. The result is a string before `print` or the
  page sees it, so looking at what `print` receives is too late.
- `print` writes each argument in one piece (checked), so a result's text always arrives whole at the
  runner's `_Output.write`, perhaps inside a longer string.
- `Result._repr_latex_()` exists for notebooks, but leaves out the unit of a result that depends on a
  `Var` and the note "no closed form". sympy's printer puts factors in alphabetical order, writes
  `Q_prime` with a subscript, reads names like `xbar` as accents, and prints all digits of a decimal.
- KaTeX drew 200 formulas of problem size in 0.09 s in Node on a fast desktop. Making the LaTeX of a
  four-charge potential takes 0.75 ms there in Python, several times more in a browser.
- `tests/online` checks that a run of an example makes no request at all. KaTeX's fonts are fetched
  by the browser only when first used, which would now be during a run.

## Goals / Non-Goals

**Goals:**
- A student's program cannot notice the typesetting: strings, their lengths and their order are the
  same.
- The plain text is always there, as what is copied and as what is shown when anything goes wrong.
- The core library knows nothing about the page, and the Python side is tested without a browser.

**Non-Goals:**
- Finding formulas in arbitrary text or parsing the printed text back into a formula.

## Decisions

**D1. The runner remembers results when they become text, and finds that text in the output.**
`results.py` gets a hook, `on_text`, None by default. `Result.__str__` calls it with the result and
its text; `__repr__` does not, so a list of results stays text. While a program runs, `web/runner.py`
sets the hook and keeps text → result. `_Output.write` looks for the remembered texts in what is
written, longest first, and only where no letter, digit, `_`, `|` or `/` touches either end, so that
`V = 1 V` is not found inside `V = 1 V/m`. Alternatives:
- *Invisible marks around the text in `__str__`*: every string a student gets would be different from
  the one on a computer (`len`, slicing, comparing, saving).
- *A page-only `show(result)` function*: the examples and students' programs would need changes.
- *Recognising formulas in the text by their form*: needs a parser, and would be wrong now and then.

Two results with the same text have the same LaTeX for all a student can see, so the last one wins.

**D2. The cost has a limit.** LaTeX is made only for a result that is found in the output. The runner
keeps the last 1000 texts, skips the search when the written text has no ` = `, which every result
has, and after 200 formulas removes the hook for the rest of the run. Formulas whose LaTeX is longer
than 2000 characters stay text: a four-charge potential has under 400, and one of that length is many
screens wide. The character limit of a run counts the text as before and is applied first; a result
cut by it is no longer found, so it stays text.

**D3. A new message, `formula`.** `{"type": "formula", "text", "tex"}` is sent in order between `out`
messages. `text` is the exact printed text, so joining the texts of both kinds gives the output as it
was, which is how tests compare it. Any exception while making LaTeX sends the text as `out`.

**D4. One LaTeX form of a whole result.** `Result` gets a method that mirrors `__str__`: name,
formula, number, unit in upright letters, the note as text. Braces around the parts let a line break
only before the number. `_repr_latex_` is that between `$` signs,
so notebooks and the page show the same. A result that depends on a `Var` has its unit in brackets, as
in the text. One that has neither a formula nor a number has only its explanation in words, and the
page leaves it as text.

**D5. Our own product and symbol printing in `_LatexPrinter`.**
- `_print_Mul`: sign, then a fraction of two products, each sorted by number, `π`, `ε₀`, `ε_r`, and then
  sympy's order. Factors stand side by side, as in the book, with a thin space only beside a name in
  upright letters and `\cdot` before a number. sympy offers
  an order only through the sort key of its symbols, which would also change the text form and formulas.
- Symbols: the split into name and subscript that `display_name` makes, with Greek letters as TeX, a
  prime for `_prime`, trailing digits as a subscript, and `\mathrm` for longer names. sympy's accents
  are not used, so that a name is read the same way in text and in LaTeX.
- `_print_Piecewise` with full-size fractions and room between the rows, which touched otherwise.
- `_print_Float` with the same 6 digits as the text, and `_print_Relational` with the same turning of
  conditions; the part that turns them is shared by both printers.

The picture's own names (`viz/labels.to_tex`) stay as they are: they name bodies, not parameters.

**D6. `web/output.js` takes over the output from `page.js`.** It has the queue that is shown once per
frame, which now holds pieces of text and formulas in order, notes and errors, clearing, and copying.
A formula is a `span.formula` with its text in `data-text`, inside the same `pre` as the text around
it. KaTeX draws it with `\displaystyle`, so fractions are not tiny, with `throwOnError`; if it
throws, the span becomes the text. KaTeX's default output includes MathML, which screen readers read.

**D7. Wide formulas.** A formula is an ordinary part of its line, so it shares the baseline of its
label. After it is shown, and when the output's width changes, one that is wider than the output gets the
class `wide`: a block that may break before the number (D4) and scrolls sideways by itself. Making
every formula such a block was tried: a block that scrolls has no baseline, and labels stood crooked.

**D8. Copying.** On `copy`, if the selection touches a formula, the page takes a clone of the selection,
puts `data-text` in place of each formula and writes plain text to the clipboard. A selection inside
one formula gives that formula's text. Without a formula the browser copies as always.

**D9. KaTeX's fonts are loaded with the page**, the upright, italic and four size fonts (62 KB): text does
not jump when the first formula appears, and a run still makes no request.

**D10. sympy expressions are found the same way as results.** (Added after the user saw problem 27 on
the page.) sympy makes text in one place, `Basic.__str__` and `__repr__`, which a list also calls for
its items. While a program runs, the runner puts its own function there, which gives the same text and
remembers the expression, but only when the caller is the program itself: sympy and FieldLab make text
of expressions for their own needs. The LaTeX comes from the same printer as for results. The brackets
and commas of a list stay text.

A name or a number alone (`a`, `0`) could be found in any text, and `a` is a Serbian word. It is
typeset only as an item of a list, tuple, set or dict, and only in the next text that is written, so
`[-a, a]` is not half formula and half text. An expression is not found where `*` or `/` touches it,
since it would be a part of another one. Alternative: changing problem 27 to print a FieldLab result;
students who call `sympy.solve` would still get `sqrt(2)*a/2`.

## Risks / Trade-offs

- [A student writes the same text as a result by hand] → It is typeset too. It says the same thing.
- [A result's text goes through `replace`, `textwrap` or a cut] → It is shown as text, as today.
- [The new order of factors is wrong for some expression] → The tests read the LaTeX of every
  example's formulas back into sympy, or compare values where it cannot be read, so a lost sign or
  factor fails.
- [The text form still shows `Q_prime` when copied] → Accepted here; changing it changes what `print`
  gives on a computer and can be decided separately.
- [Firefox and WebKit treat copying and inline scrolling differently] → `online.yml` runs the
  browser tests in all three.

## Migration Plan

Merging to `main` publishes the page after its tests pass. Rollback is running the workflow on the
commit before. `latex()` gives a different string for the same formula, so a project that compares
such strings must update them; none is known.
