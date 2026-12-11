#!/usr/bin/env bash
# FieldLab installer for macOS and Linux (install.ps1 does the same on Windows).
#
#   bash install.sh                  project in ~/fieldlab-project
#   bash install.sh another-project  another project, in ~/another-project
#
# Every step may be repeated: running it again repairs or updates the same project.
# FieldLab comes from the wheel next to this script, else from GitHub; FIELDLAB_SOURCE overrides.
# Must run on macOS's bash 3.2. Everything is in main(), so that `curl ... | bash` reads it all first.

set -u

GITHUB_SOURCE="https://github.com/zorban/fieldlab/archive/refs/heads/main.zip"
GITHUB_WHEELS="https://github.com/zorban/fieldlab/raw/main/install/wheels"
PYTHON_VERSION="3.13"                     # the newest with ready-made packages for Manim
PYCAIRO="pycairo-1.29.2-cp313-cp313-macosx"  # made by scripts/build_pycairo_macos.sh
TEX_PACKAGES="standalone preview dvisvgm babel-english"

# --- Messages -------------------------------------------------------------------------------
MSG_HELLO="FieldLab: instalacija. Traje 5 do 15 minuta; ne zatvaraj ovaj prozor."
MSG_FOLDER="Folder projekta:"
MSG_STEP_SYSTEM="Sistemski paketi"
MSG_STEP_UV="uv (instalira Python i biblioteke)"
MSG_STEP_PROJECT="Python $PYTHON_VERSION, FieldLab, Manim i IPython"
MSG_STEP_FILES="Početni fajlovi i primeri"
MSG_STEP_TEX="LaTeX za natpise (TinyTeX)"
MSG_STEP_CHECK="Provera: probni 3D crtež"
MSG_SUDO="Fale sistemski paketi. Pokrećem komandu ispod; ona traži lozinku tvog računara (dok je kucaš, ništa se ne vidi):"
MSG_UNKNOWN_LINUX="Ne poznajem ovu distribuciju. Instaliraj ručno pa pokreni ponovo: curl, awk, perl, xz, C i C++ kompajler, pkg-config, razvojne pakete za cairo i pango, font DejaVu."
MSG_UNKNOWN_SYSTEM="Ova skripta je za macOS i Linux. Na Windows-u koristi install.bat ili install.ps1."
MSG_FAILED="Nije uspelo:"
MSG_LOG="Ceo zapis je u fajlu:"
MSG_RETRY="Proveri vezu sa internetom i pokreni istu komandu ponovo; završeni koraci se ne kvare. Ako opet ne uspe, pošalji taj fajl nastavniku."
MSG_OLD_TEX="Ako zapis pominje stariju verziju (older than remote repository), obriši folder TinyTeX-a pa pokreni ponovo:"
MSG_DONE="Gotovo! Sve radi."
MSG_NEXT="Otvori NOV terminal i pokreni svoj prvi zadatak:"
MSG_VSCODE="U VS Code-u: File > Open Folder > folder projekta, otvori my_problem.py i klikni ▷."

# --- Helpers --------------------------------------------------------------------------------
say()  { printf '%s\n' "$@"; }
step() { printf '\n==> %s\n' "$*"; STEP="$*"; }

fail() {
    say "" "" >&2
    say "$MSG_FAILED $STEP" >&2
    if [ -s "$LOG" ]; then
        say "----------------------------------------" >&2
        tail -n 15 "$LOG" >&2
        say "----------------------------------------" >&2
        say "$MSG_LOG $LOG" >&2
    fi
    [ $# -eq 0 ] || say "$@" >&2
    say "$MSG_RETRY" >&2
    exit 1
}

# Run a command quietly, with its output in the log.
quiet() {
    printf '\n$ %s\n' "$*" >>"$LOG"
    "$@" >>"$LOG" 2>&1 </dev/null
}

have() { command -v "$1" >/dev/null 2>&1; }

# Download to a file and run it, so that a broken download is not run halfway.
run_from_web() {   # run_from_web <shell> <url> [arguments...]
    local shell="$1" url="$2" file status
    shift 2
    file="$(mktemp)" || return 1
    quiet curl -fsSL --retry 3 "$url" -o "$file" && quiet "$shell" "$file" "$@"
    status=$?
    rm -f "$file"
    return $status
}

# --- Steps ----------------------------------------------------------------------------------
linux_ready() {
    have curl && have awk && have perl && have xz && have tar && have cc && have c++ && have pkg-config \
        && pkg-config --exists cairo pangocairo pangoft2 \
        && have fc-list && [ -n "$(fc-list :lang=sr 2>/dev/null)" ]
}

install_linux_packages() {
    linux_ready && return 0
    local install
    if have apt-get; then
        install="apt-get install -y curl ca-certificates perl xz-utils build-essential pkg-config libcairo2-dev libpango1.0-dev fontconfig fonts-dejavu-core"
    elif have dnf; then
        install="dnf install -y curl gawk perl xz tar gcc gcc-c++ pkgconf-pkg-config cairo-devel pango-devel fontconfig dejavu-sans-fonts"
    elif have pacman; then
        install="pacman -S --needed --noconfirm curl gawk perl xz tar base-devel cairo pango fontconfig ttf-dejavu"
    elif have zypper; then
        install="zypper --non-interactive install curl gawk perl xz tar gzip gcc gcc-c++ pkg-config cairo-devel pango-devel fontconfig dejavu-fonts"
    else
        fail "$MSG_UNKNOWN_LINUX"
    fi
    local sudo=""
    [ "$(id -u)" -eq 0 ] || sudo="sudo"
    say "$MSG_SUDO" "" "    $sudo $install" ""
    # shellcheck disable=SC2086  # the command is split into words on purpose
    {
        if have apt-get; then $sudo apt-get update </dev/null >>"$LOG" 2>&1; fi
        $sudo $install </dev/null >>"$LOG" 2>&1 || fail
    }
    linux_ready || fail "$MSG_UNKNOWN_LINUX"
}

install_uv() {
    export PATH="$HOME/.local/bin:$PATH"
    have uv || run_from_web sh https://astral.sh/uv/install.sh || fail
    have uv || fail
}

# pycairo is the only library without a ready-made package for macOS on PyPI. With ours a student
# needs no Homebrew, compiler or password (on an older macOS Homebrew compiles all of it).
get_pycairo() {
    # A terminal under Rosetta says x86_64 on Apple Silicon, but uv installs the native Python.
    if [ "$(sysctl -n hw.optional.arm64 2>/dev/null)" = 1 ]; then
        PYCAIRO="${PYCAIRO}_11_0_arm64.whl"
    else
        PYCAIRO="${PYCAIRO}_10_15_x86_64.whl"
    fi
    mkdir -p wheels || fail
    if [ -n "$HERE" ] && [ -f "$HERE/wheels/$PYCAIRO" ]; then
        cp "$HERE/wheels/$PYCAIRO" wheels/ || fail
    elif [ ! -f "wheels/$PYCAIRO" ]; then
        quiet curl -fsSL --retry 3 "$GITHUB_WHEELS/$PYCAIRO" -o wheels/pycairo.part || fail
        mv wheels/pycairo.part "wheels/$PYCAIRO" || fail
    fi
}

# The newest version of a library may have no ready-made package for an Intel or an older Mac, and
# uv would then compile it. Find the newest ones that have it for this Mac. Only srt never has one,
# but it is pure Python.
ready_made_versions() {   # ready_made_versions <requirement...>
    printf '%s\n' "$@" >wheels/wanted.txt || fail
    quiet uv venv --allow-existing || fail
    quiet uv pip compile --upgrade --only-binary :all: --no-binary srt --no-binary fieldlab \
        --no-header --no-annotate wheels/wanted.txt -o wheels/all.txt || fail
    grep "==" wheels/all.txt >wheels/versions.txt || fail
    rm -f wheels/wanted.txt wheels/all.txt
}

install_project() {
    if [ ! -f pyproject.toml ]; then
        cat >pyproject.toml <<TOML || fail
[project]
name = "fieldlab-project"
version = "0.1.0"
requires-python = ">=3.13,<3.14"
dependencies = []

[tool.uv]
# The system's Python may lack what is needed to build Manim's dependencies.
python-preference = "only-managed"
TOML
        printf '%s\n' "$PYTHON_VERSION" >.python-version || fail
    fi
    local source="${FIELDLAB_SOURCE:-}" wheel="" old
    if [ -z "$source" ] && [ -n "$HERE" ]; then
        for wheel in "$HERE"/fieldlab-*.whl; do
            [ -f "$wheel" ] && source="$wheel"
        done
    fi
    case "$source" in
        "") source="$GITHUB_SOURCE" ;;
        *.whl)
            # The project keeps its own copy, so that the unpacked bundle can be deleted.
            if [ -f "$source" ]; then
                mkdir -p wheels && cp "$source" wheels/ || fail
                source="./wheels/$(basename "$source")"
            fi ;;
    esac
    set -- "fieldlab[viz] @ $source" ipython
    if [ "$SYSTEM" = Darwin ]; then
        get_pycairo
        set -- "$@" "pycairo @ ./wheels/$PYCAIRO"
        ready_made_versions "$@"
        set -- "$@" --constraints wheels/versions.txt
    fi
    quiet uv add --upgrade-package fieldlab --reinstall-package fieldlab --refresh-package fieldlab \
        "$@" || fail
    for old in wheels/fieldlab-*.whl; do
        [ "./$old" = "$source" ] || rm -f "$old"
    done
}

render_hello() { quiet uv run python -m fieldlab.viz.hello; }

install_tex() {
    local folder="$HOME/.TinyTeX" tlmgr=""
    [ "$SYSTEM" = Darwin ] && folder="$HOME/Library/TinyTeX"
    # A LaTeX that already draws is kept.
    if have latex || [ -d "$folder" ]; then
        render_hello && return 0
    fi
    if ! ls "$folder"/bin/*/tlmgr >/dev/null 2>&1; then
        # The first argument is a folder for the downloaded archive (none). Without --no-path it
        # would ask for a password on macOS; fieldlab finds TinyTeX without PATH.
        run_from_web sh https://tinytex.yihui.org/install-bin-unix.sh "" --no-path || fail
    fi
    for tlmgr in "$folder"/bin/*/tlmgr; do :; done
    # shellcheck disable=SC2086
    quiet "$tlmgr" install $TEX_PACKAGES || quiet "$tlmgr" install $TEX_PACKAGES \
        || fail "$MSG_OLD_TEX $folder"
}

main() {
    SYSTEM="$(uname -s)"
    STEP=""
    LOG="/dev/null"
    case "$SYSTEM" in
        Darwin | Linux) ;;
        *) say "$MSG_UNKNOWN_SYSTEM" >&2; exit 1 ;;
    esac

    HERE=""
    if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
        HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    fi
    local project="${1:-fieldlab-project}"
    case "$project" in
        /*) ;;
        *) project="$HOME/$project" ;;
    esac
    unset VIRTUAL_ENV

    say "$MSG_HELLO" "$MSG_FOLDER $project"
    STEP="$MSG_FOLDER $project"
    mkdir -p "$project" && cd "$project" || fail
    LOG="$project/install.log"
    : >"$LOG" || { LOG=/dev/null; fail; }

    if [ "$SYSTEM" = Linux ]; then
        step "$MSG_STEP_SYSTEM"
        install_linux_packages
    fi
    step "$MSG_STEP_UV"
    install_uv
    step "$MSG_STEP_PROJECT"
    install_project
    step "$MSG_STEP_FILES"
    quiet uv run python -m fieldlab.start || fail
    step "$MSG_STEP_TEX"
    install_tex
    step "$MSG_STEP_CHECK"
    quiet uv run python -m fieldlab.doctor --viz || fail
    render_hello || fail

    say "" "$MSG_DONE" "" "$MSG_NEXT" "" "    cd \"$project\"" "    uv run my_problem.py" "" "$MSG_VSCODE"
}

main "$@"
