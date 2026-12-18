# Tasks

## 1. Package

- [x] 1.1 `fieldlab.tinytex.use_tinytex()` (D3), called by `require_manim()` and `doctor`; tests for a prepared TinyTeX, an unprepared one and none
- [x] 1.2 Drop ffmpeg from `doctor`, its tests, `tests/viz/conftest.py` and the messages
- [x] 1.3 `fieldlab.start` and the examples in the wheel (D5); tests from the checkout and from a built wheel

## 2. Installers

- [x] 2.1 `install/install.sh` for macOS and Linux (D1, D2, D4)
- [x] 2.2 `install/install.ps1` and `install/install.bat` for Windows (D1, D2, D4)
- [x] 2.3 `install/README.txt` and `scripts/student_bundle.py`; tests for the zip's contents, the scripts' syntax and the ASCII rule
- [x] 2.4 `.github/workflows/install.yml`, started by hand

## 3. Docs

- [x] 3.1 `docs/instalacija.md`, `README.md` and `examples/README.md`
- [x] 3.2 Version 0.10.2.dev0 in `pyproject.toml` and `uv.lock`

## 4. Verification

- [x] 4.1 Run the bundle in clean containers (Ubuntu, Debian, Fedora, Arch, openSUSE): first install, second run, update, another project, and a failing download
  - Result: all five pass. Found and fixed: Debian's own Python 3.13 has no headers, so the project uses only uv's Python; openSUSE's image has no awk, which uv's installer needs.
- [x] 4.2 Run `install.ps1` in PowerShell on Linux as far as it goes
  - Result: with the Python name changed for Linux and TinyTeX already there, the install, the failed download and `iex` behave; PSScriptAnalyzer finds no syntax newer than 5.1. Installing uv and TinyTeX on Windows is left to 4.4.
- [x] 4.3 `uv run pytest`, `uv run pytest -m slow`, `uv run ruff check`, `openspec validate one-step-install --strict`
- [x] 4.3a Fix `view.render()` on Windows when TEMP has a short name (`RUNNER~1`) or letters outside ASCII (`Đorđe`), found by the first two runs of `install.yml`: `viz.render_folder()`, also for LaTeX in the hello scene, with tests
- [x] 4.4 Run `install.yml` on GitHub: Windows, macOS and Linux pass
  - Result: all pass in run 48780274208, on Windows also for a user called Đorđe Šćepanović. The macOS machine already had Homebrew and Xcode, which hid the problem in 4.6.
- [x] 4.6 Run the bundle in a macOS 14 virtual machine on Intel, with Xcode hidden and an empty home folder; replace Homebrew with our own pycairo (D6)
- [x] 4.7 Run `install.yml` again: Apple Silicon and Intel Macs with Xcode hidden
  - Result: all four pass in run 48809476770 (macOS 26 on Apple Silicon, macOS 15 on Intel, Windows, Linux). The interactive window is untested on macOS.
- [ ] 4.5 The user tries the bundle on a student's Windows computer
