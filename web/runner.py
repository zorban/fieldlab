"""Runs a student's program on the page, as ``python program.py`` would (fieldlab-online design D3).

The worker (worker.js) calls :func:`run` with the program and a function that takes one message as
JSON text. Messages: ``out`` (printed text), ``warning``, ``limit`` (the rest of the output is left
out), ``view`` (a picture), ``error`` and, always last, ``done``. Nothing here needs a browser, so
tests/test_online_runner.py runs it in ordinary Python.
"""

import builtins
import contextlib
import importlib
import io
import json
import linecache
import sys
import traceback
import types
import warnings

import fieldlab.settings
from fieldlab.viz import online

FILE = "program.py"
OUTPUT_LIMIT = 100_000      # characters a run may print
#: The same formula takes several times longer in a browser than on a computer (design D9).
FORMULA_TIME_LIMIT = 15.0


class _Output(io.TextIOBase):
    """Standard output and error of the program, sent on at once and cut at the limit."""

    def __init__(self, send):
        self._send, self._left = send, OUTPUT_LIMIT

    def writable(self):
        return True

    def write(self, text):
        if text and self._left > 0:
            self._send("out", text=text[:self._left])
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
    output = _Output(send)
    try:
        with (contextlib.redirect_stdout(output), contextlib.redirect_stderr(output),
              warnings.catch_warnings()):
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
        builtins.input = input_before
        if main_before is not None:
            sys.modules["__main__"] = main_before
        send("done")
