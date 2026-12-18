#!/usr/bin/env bash
# Bundle three.js, CodeMirror and KaTeX for FieldLab online into web/vendor/, which is committed.
#
#   scripts/online_vendor.sh
#
# Needs npm. Versions are in scripts/online_vendor/package.json and its lock file; to update one,
# change it there, run `npm install --package-lock-only --ignore-scripts` in that folder, then this.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
SOURCE=scripts/online_vendor OUT=web/vendor

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
cp "$SOURCE"/* "$work"
(cd "$work" && npm ci --ignore-scripts --no-audit --no-fund --silent)

rm -rf "$OUT"
mkdir -p "$OUT/fonts"
(cd "$work" && node_modules/.bin/esbuild three.js codemirror.js katex.js \
	--bundle --minify --format=esm --target=es2022 --legal-comments=none --outdir=out --log-level=warning)
cp "$work"/out/*.js "$OUT"

# KaTeX's styles with the .woff2 fonts only: every browser that runs the page has them
katex="$work/node_modules/katex/dist"
sed -E 's/,url\([^)]*\.(woff|ttf)\) format\("[a-z]+"\)//g' "$katex/katex.min.css" >"$OUT/katex.css"
cp "$katex"/fonts/*.woff2 "$OUT/fonts"

# the licences of everything that went into the bundles
(
	cd "$work/node_modules"
	for folder in three katex style-mod w3c-keyname crelt @marijn/find-cluster-break \
		@codemirror/* @lezer/*; do
		echo "=== $folder $(node -p "require('./$folder/package.json').version")"
		cat "$folder"/LICENSE*
		echo
	done
) >"$OUT/LICENSES.txt"
du -sh "$OUT"
