# Proposal

## Why

FieldLab is ready for its first students, in Serbia. Today a student follows a long guide: Python
3.13, Git, ffmpeg, a LaTeX distribution of up to 5 GB, a virtual environment, then pip from GitHub.
Each step is a place to give up, and the repository is private, so the last step fails for a
student without access.

## What Changes

- **One installer per platform**: `install/install.bat` (double-click) with `install.ps1` on
  Windows, `install/install.sh` on macOS and Linux. It installs uv, Python 3.13, FieldLab with
  Manim, IPython and a small LaTeX, makes a project folder `fieldlab-project` in the home folder,
  and proves that it works by rendering the hello world scene. Running it again repairs or updates.
- **A bundle to hand out**: `uv run python scripts/student_bundle.py` writes
  `dist/fieldlab-install.zip` with the installers, a short `README.txt`, the FieldLab
  wheel and pycairo for macOS, which PyPI does not have. Students need no GitHub account, so it works while the repository is private. Without a
  wheel next to it, the installer takes FieldLab from GitHub, which works once it is public.
- **`python -m fieldlab.start`** puts a first program, `my_problem.py`, and the gallery's examples,
  `examples/`, in the current folder. It never overwrites a file.
- **TinyTeX instead of a full LaTeX**: about 50 MB to download and no administrator rights.
  FieldLab finds it by itself, so PATH does not matter.
- **ffmpeg is no longer asked for.** Manim encodes video with PyAV, which brings its own libraries;
  every output format was rendered on a machine without ffmpeg. `doctor` stops checking it.
- `docs/instalacija.md` starts with the installer and keeps the manual steps, now without ffmpeg.
- **Drawing works whatever the user is called on Windows.** LaTeX could not read a temporary folder
  with a short name such as `RUNNER~1`, or with letters such as đ. Running the installer on Windows
  found both.
- Version 0.10.2.dev0.

## Non-goals

- Other languages. The installers keep their messages in one block, ready for translation.
- Publishing on PyPI or making the repository public.
- Installing VS Code or Jupyter.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `project-setup`: new requirements for the installer, the bundle, the starter files and finding
  TinyTeX; "Environment check" and "Installation guide" no longer ask for ffmpeg.

## Impact

- New: `install/`, `scripts/student_bundle.py`, `src/fieldlab/start.py`, `src/fieldlab/tinytex.py`,
  `.github/workflows/install.yml` (started by hand; runs the installers on Windows, macOS and Linux).
- Changed: `doctor.py`, `viz/__init__.py`, messages that name ffmpeg, `pyproject.toml` (the wheel
  carries the examples), `README.md`, `docs/instalacija.md`, `examples/README.md`.
- No change to calculations or pictures.
