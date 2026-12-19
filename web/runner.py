"""Runs a student's program on the page, as ``python program.py`` would (fieldlab-online design D3).

The worker (worker.js) calls :func:`run` with the program and a function that takes one message as
JSON text. Messages: ``out`` (printed text), ``formula`` (the printed text of a result or of a
sympy expression, and its LaTeX), ``warning``, ``limit`` (the rest of the output is left out),
``view`` (a picture), ``error`` and, always last, ``done``. The texts of ``out`` and ``formula``
together are what was printed.
Nothing here needs a browser, so tests/test_online_runner.py runs it in ordinary Python.
"""

import builtins
import contextlib
import importlib
import io
import json
import linecache
import re
import sys
import traceback
import types
import warnings

import sympy

import fieldlab.settings
from fieldlab import results
from fieldlab.printing import flatex
from fieldlab.viz import online

FILE = "program.py"
OUTPUT_LIMIT = 100_000      # characters a run may print
FORMULA_LIMIT = 200         # results of a run shown as formulas; the rest stay text
FORMULA_LENGTH = 2000       # characters of LaTeX; a longer formula is many screens wide
REMEMBERED = 1000           # results that became text and may still be printed
#: Where a remembered text counts: "V = 1 V" is not the result in "V = 1 V/m", and "x + 1" is not
#: the expression in "2*x + 1".
WHOLE = r"(?<![\w|/*])(?<!\d\.)%s(?![\w|/*(]|\.\d)"
#: A name or a number alone counts only as a part of a list, tuple, set or dict.
IN_A_LIST = r"(?:(?<=[\[({])|(?<=, )|(?<=: ))%s(?=[\])},:])"
#: The same formula takes several times longer in a browser than on a computer (design D9).
FORMULA_TIME_LIMIT = 15.0


class _Formulas:
    """Finds results in what a program prints (change formulas-online, design D1, D2).

    A result is text before ``print`` gets it, as in ``print(f"E: {E}")``. So every result that
    becomes text is remembered, and its text is looked for in the output. The same goes for the
    sympy expressions that the program itself turns into text (D10)."""

    def __init__(self):
        self._results, self._left = {}, FORMULA_LIMIT
        self._atoms, self._expressions = {}, False

    def remember_expression(self, expr, text):
        if self._left <= 0:
            return
        if expr.is_Atom:        # "a" and "0" are in any text, so only for the next one written
            self._atoms[text] = expr
        else:
            self._expressions = True
            self.remember(expr, text)

    def remember(self, result, text):
        self._results.pop(text, None)       # the newest is the last
        self._results[text] = result
        if len(self._results) > REMEMBERED:
            del self._results[next(iter(self._results))]

    def split(self, text):
        """``text`` in pieces ``(text, LaTeX or None)``, in order."""
        while (self._left > 0 and (" = " in text or self._expressions or self._atoms)
               and (found := self._first(text))):
            start, known, thing = found
            tex = self._tex(thing)
            if start:
                yield text[:start], None
            yield known, tex
            text = text[start + len(known):]
            if tex is not None:
                self._left -= 1
        if self._left <= 0:
            results.on_text = None
            self._results.clear()
        self._atoms.clear()
        if text:
            yield text, None

    def _first(self, text):
        """The place, text and object of the first one in ``text``, the longest if several fit."""
        found = None
        for things, pattern in (self._results, WHOLE), (self._atoms, IN_A_LIST):
            for known, thing in things.items():
                if known in text and (match := re.search(pattern % re.escape(known), text)):
                    here = match.start(), -len(known), known, thing
                    found = here if found is None else min(found, here, key=lambda one: one[:2])
        return found and (found[0], *found[2:])

    @staticmethod
    def _tex(thing):
        try:
            tex = thing.full_latex() if isinstance(thing, results.Result) else flatex(thing)
        except Exception:       # the text is always good enough
            return None
        return tex if tex is not None and len(tex) <= FORMULA_LENGTH else None


@contextlib.contextmanager
def _expressions_in_text(remember):
    """Calls ``remember`` for each sympy expression that the program makes text of, also in a list.

    sympy and FieldLab do it too, for their own needs, so the caller must be the program."""
    to_text = sympy.Basic.__str__

    def text_of(expr):
        text, caller = to_text(expr), sys._getframe(1)
        if caller.f_code.co_name == "__format__":       # sympy's own, for an f-string
            caller = caller.f_back
        if caller.f_code.co_filename == FILE:
            remember(expr, text)
        return text

    sympy.Basic.__str__ = sympy.Basic.__repr__ = text_of        # over those of its base class
    try:
        yield
    finally:
        del sympy.Basic.__str__, sympy.Basic.__repr__


class _Output(io.TextIOBase):
    """Standard output and error of the program, sent on at once and cut at the limit."""

    def __init__(self, send, formulas):
        self._send, self._left, self._formulas = send, OUTPUT_LIMIT, formulas

    def writable(self):
        return True

    def write(self, text):
        if text and self._left > 0:
            for piece, tex in self._formulas.split(text[:self._left]):
                if tex is None:
                    self._send("out", text=piece)
                else:
                    self._send("formula", text=piece, tex=tex)
        if self._left >= 0 and len(text) > self._left:
            self._send("limit", characters=OUTPUT_LIMIT)
            self._left = -1     # said once
        elif self._left > 0:
            self._left -= len(text)
        return len(text)


def _no_input(prompt=""):
    raise RuntimeError("input() does not work on this page; write the value in the program, "
                       "for example a = 0.2")


def _line(number):
    return linecache.getline(FILE, number).strip() if number else ""


def _report(err) -> dict:
    """What went wrong and on which line of the program, without lines from inside libraries."""
    if isinstance(err, SyntaxError) and err.filename == FILE:
        line, message = err.lineno, err.msg
    else:
        lines = [frame.lineno for frame in traceback.extract_tb(err.__traceback__)
                 if frame.filename == FILE]
        line = lines[-1] if lines else None
        # without the exception's name in front, but with Python's "Did you mean" hints
        text = "".join(traceback.TracebackException.from_exception(err).format_exception_only())
        message = text.strip().partition(": ")[2] or str(err)
    skip = err.__traceback__.tb_next if err.__traceback__ else None      # this file's own frame
    full = "".join(traceback.format_exception(type(err), err, skip))
    return {"name": type(err).__name__, "message": message, "line": line, "text": _line(line),
            "full": full}


def run(source: str, send_json) -> None:
    def send(kind, **data):
        send_json(json.dumps({"type": kind, **data}, ensure_ascii=False))

    def show_warning(message, category, filename, lineno, file=None, line=None):
        send("warning", name=category.__name__, message=str(message),
             line=lineno if filename == FILE else None)

    importlib.reload(fieldlab.settings)     # as if FieldLab had just been imported
    fieldlab.settings.formula_time_limit = FORMULA_TIME_LIMIT
    linecache.cache[FILE] = (len(source), None, source.splitlines(keepends=True), FILE)
    module = types.ModuleType("__main__")
    module.__file__ = FILE
    main_before, input_before = sys.modules.get("__main__"), builtins.input
    sys.modules["__main__"], builtins.input = module, _no_input
    # the view is JSON already: put it into the message as it is
    online.connect(lambda view: send_json('{"type":"view","view":' + view + "}"))
    formulas = _Formulas()
    results.on_text = formulas.remember
    output = _Output(send, formulas)
    try:
        with (contextlib.redirect_stdout(output), contextlib.redirect_stderr(output),
              warnings.catch_warnings(), _expressions_in_text(formulas.remember_expression)):
            warnings.simplefilter("default")
            # meant for the authors of libraries, not for students; Python hides them too
            for kind in (DeprecationWarning, PendingDeprecationWarning, ImportWarning,
                         ResourceWarning):
                warnings.simplefilter("ignore", kind)
            warnings.showwarning = show_warning
            exec(compile(source, FILE, "exec"), module.__dict__)
    except SystemExit as err:
        if isinstance(err.code, str):
            output.write(err.code + "\n")
    except BaseException as err:
        send("error", **_report(err))
    finally:
        online.connect(None)
        results.on_text = None
        builtins.input = input_before
        if main_before is not None:
            sys.modules["__main__"] = main_before
        send("done")
