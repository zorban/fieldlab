# Design

## Context

Measured in a clean `ubuntu:24.04` container, as a user without ffmpeg or LaTeX:

- uv installs itself, Python 3.13 and all packages. With only `requires-python = ">=3.13"` it picked
  Python 3.15, for which Manim's compiled dependencies have no wheels.
- pycairo has wheels for Windows only, manimpango for Windows and macOS. Linux therefore compiles
  both (needs `sudo` for the `-dev` packages) and macOS compiles pycairo (needs Homebrew's cairo).
- The standard TinyTeX bundle needs only `standalone`, `preview`, `dvisvgm` and `babel-english`
  added for FieldLab's labels.

## Decisions

### D1. A uv project, not an activated environment

The student gets a folder with `pyproject.toml` (`requires-python = ">=3.13,<3.14"`), `.venv` and
`uv.lock`. `uv run my_problem.py` needs no activation, and VS Code finds `.venv` in the opened
folder by itself. A second project is the same installer with another folder name.

The folder is in the home folder, not in Documents, which OneDrive often syncs on Windows. When
the Windows home path has letters outside ASCII (a user called Đorđe), LaTeX is unreliable there,
so the default is `C:\fieldlab-project`.

### D2. FieldLab from the wheel next to the script, else GitHub

The wheel is copied to `wheels/` in the project, so the project keeps working when the unpacked
bundle is deleted. GitHub is read as a `.zip` archive, so Git is not needed. `FIELDLAB_SOURCE`
overrides both.

### D3. TinyTeX, found by FieldLab

`fieldlab.tinytex.use_tinytex()` puts TinyTeX first on this process's PATH when it has the packages
Manim needs (`standalone.cls`, `dvisvgm`). Another TinyTeX, such as one installed by R without them,
is left alone. `require_manim()` and `doctor` call it. This removes "close the terminal, or log
out" from the steps, and the administrator password that TinyTeX wants on macOS only to set PATH.

A LaTeX that is already installed is kept if the hello world scene renders with it.

### D4. Thin scripts, the rest in Python

The two scripts differ per platform and are hard to test, so they only install and call
`fieldlab.start`, `fieldlab.doctor` and `fieldlab.viz.hello`. Each step is safe to repeat. Output of
the tools goes to `install.log` in the project; the student sees one line per step, and on a
failure the end of the log and what to do.

`install.ps1` is pure ASCII (Serbian without diacritics): Windows PowerShell 5.1 reads a file
without a BOM in the local code page, and a BOM breaks `irm ... | iex`.

### D5. Examples travel in the wheel

The wheel carries `examples/*.py` as `fieldlab/examples/`; from a checkout `fieldlab.start` reads
`examples/` directly. The pictures and the index stay out.

## Risks / Trade-offs

- **[No Windows or macOS machine here]** → The workflow `install.yml` runs the real installers on
  both; until it has passed, those two are untested.
- **[A bundled wheel goes stale]** → Hand out a new zip; running it updates the same folder and
  leaves the student's files alone.
- **[TinyTeX from an earlier TeX Live year cannot install packages]** → The message says which folder
  to delete before running the installer again.
