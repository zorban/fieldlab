#!/usr/bin/env bash
# Build pycairo for macOS with cairo inside it, so that a student needs no Homebrew and no compiler.
#
#   bash scripts/build_pycairo_macos.sh <output folder>
#
# PyPI has ready-made pycairo for Windows only. The results are kept in install/wheels; run this
# again only for a new pycairo or a new Python. It needs a Mac with Xcode's command line tools and
# uv, and builds for Intel and Apple Silicon on either of them. Manim only draws into pictures in
# memory, so cairo is built without fonts, X11 and Quartz; text comes from manimpango, which has
# its own cairo.

set -euo pipefail

PYCAIRO="1.29.2"
PYCAIRO_SHA256="3e69fff74fe64f5ba2dfa31f67c6bdf26413342574047437d2ac520d35e9a489"
PYTHON="3.13"

mkdir -p "$1"
out="$(cd "$1" && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
cd "$work"

uv venv -q --managed-python --python "$PYTHON" tools
# shellcheck disable=SC1091
. tools/bin/activate
uv pip install -q meson ninja meson-python build wheel

curl -fsSLO "https://files.pythonhosted.org/packages/source/p/pycairo/pycairo-$PYCAIRO.tar.gz"
echo "$PYCAIRO_SHA256  pycairo-$PYCAIRO.tar.gz" | shasum -a 256 -c -
tar xf "pycairo-$PYCAIRO.tar.gz"
mkdir "pycairo-$PYCAIRO/subprojects"
# Meson downloads the sources of these and checks their sums.
for library in cairo pixman libpng zlib; do
    (cd "pycairo-$PYCAIRO" && meson wrap install "$library")
done

options=(--wrap-mode=nofallback --force-fallback-for=cairo,pixman,libpng,zlib
    --default-library=static -Dno-x11=true -Dcairo:png=enabled -Dcairo:zlib=enabled)
for off in dwrite fontconfig freetype quartz tee xcb xlib tests lzo glib spectre symbol-lookup; do
    options+=("-Dcairo:$off=disabled")
done
for off in gtk demos tests openmp libpng; do options+=("-Dpixman:$off=disabled"); done
arguments=(--wheel --no-isolation --outdir "$work/built")
for option in "${options[@]}"; do arguments+=("-Csetup-args=$option"); done
# Only pycairo itself goes into the wheel, not cairo's headers and libraries.
arguments+=("-Cinstall-args=--skip-subprojects")

build() {   # build <processor> <oldest macOS>
    local source="$work/source-$1" unpacked wheel library notices file
    cp -R "$work/pycairo-$PYCAIRO" "$source"
    (cd "$source" && ARCHFLAGS="-arch $1" MACOSX_DEPLOYMENT_TARGET="$2" \
        _PYTHON_HOST_PLATFORM="macosx-$2-$1" python -m build "${arguments[@]}")

    # The licenses of the libraries inside have to travel with it.
    wheel unpack --dest "$work/unpacked-$1" "$work"/built/pycairo-*"_$1.whl"
    unpacked="$work/unpacked-$1/pycairo-$PYCAIRO"
    for library in cairo pixman libpng zlib; do
        notices="$unpacked/cairo/licenses/$library"
        mkdir -p "$notices"
        for file in "$source/subprojects/$library"-*/{COPYING*,LICENSE*}; do
            [ ! -f "$file" ] || cp "$file" "$notices/"
        done
        [ -n "$(ls "$notices")" ]
    done
    # It must load without Homebrew: every library it needs has to come with macOS.
    library="$(ls "$unpacked"/cairo/_cairo*.so)"
    lipo "$library" -verify_arch "$1"
    otool -L "$library"
    if otool -L "$library" | tail -n +2 | grep -vE '^[[:space:]]+(/usr/lib/|/System/)'; then
        echo "The wheel needs a library that macOS does not have." >&2
        exit 1
    fi
    wheel pack --dest-dir "$out" "$unpacked"
}

build x86_64 10.15
build arm64 11.0

uv venv -q --python "$PYTHON" check
VIRTUAL_ENV="$PWD/check" uv pip install -q "$out/pycairo-$PYCAIRO"-*"_$(uname -m).whl"
check/bin/python - <<'PY'
import cairo
surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 40, 40)
context = cairo.Context(surface)
context.arc(20, 20, 10, 0, 6.3)
context.fill()
surface.write_to_png("check.png")
assert surface.get_data()[20 * surface.get_stride() + 83] == 255
print("pycairo", cairo.version, "with cairo", cairo.cairo_version_string(), "works")
PY
ls -l "$out"
