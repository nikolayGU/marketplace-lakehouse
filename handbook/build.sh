#!/usr/bin/env bash
# Build the handbook site. Run from handbook/ (or anywhere: the script locates itself).
#   ./build.sh            fetch tools, render diagrams, stage and build both languages into
#                         site/ru and site/en, plus site/index.html (opens ru) and site/404.html
#   ./build.sh --check    the same, then diagram drift, offline links of each site, typos, unit tests
#   ./build.sh serve      stage and build both sites (not strict, no diagram rendering), then serve
#                         site/ as static files on 127.0.0.1:8008 (the language switch needs both
#                         sites under one root; rerun to pick up edited pages)
#   ./build.sh dbt        manual only, needs Trino: dbt docs and column lineage into .cache/dbt
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd "$here/.." && pwd)"
cache="${HANDBOOK_CACHE:-${XDG_CACHE_HOME:-$HOME/.cache}/lakehouse-handbook}"
export HANDBOOK_CACHE="$cache"
# Reproducible resolution: versions are pinned and nothing newer than this date is accepted.
exclude_newer="2026-11-27"
# Not 8000: that port is the oltp-replayer (docker/compose.yaml), verify-fast and replay-burst need it.
serve_addr="127.0.0.1:8008"
# The first language is the default one (owner decision): site/index.html opens it.
langs=(ru en)
offline=()
media="$here/.cache/media"
mode="build"
case "${1:-}" in
  "") ;;
  --check) mode="check" ;;
  serve) mode="serve" ;;
  dbt) mode="dbt" ;;
  *)
    echo "usage: build.sh [--check | serve | dbt]" >&2
    exit 2
    ;;
esac

cd "$here"

step() {
  local name="$1"
  shift
  local start=$SECONDS
  echo "==> $name"
  "$@"
  echo "    $name: $((SECONDS - start)) s"
}

# --no-project: nothing is written to the repo's .venv, and a fresh clone needs no `uv sync`.
uv_env=(--no-project --exclude-newer "$exclude_newer" --with pyyaml==6.0.3)
py() { uv run "${offline[@]}" "${uv_env[@]}" python "$@"; }
zensical() { uvx "${offline[@]}" --exclude-newer "$exclude_newer" zensical==0.1.3 "$@"; }

# Use the uv cache without touching PyPI when it already holds everything; otherwise say so.
choose_network() {
  if uv run --offline "${uv_env[@]}" --with pytest==9.1.1 python -c pass >/dev/null 2>&1 &&
    zensical_probe; then
    offline=(--offline)
  else
    echo "note: uv cache is incomplete, fetching from PyPI once (needs network)" >&2
  fi
}
zensical_probe() { uvx --offline --exclude-newer "$exclude_newer" zensical==0.1.3 --version >/dev/null 2>&1; }

diagram_dirs() {
  find docs/diagrams -mindepth 1 -maxdepth 1 -type d ! -name '_*' | sort
}

# PNG is the slow part (several seconds each): redo it only when a .d2 of the folder, the
# shared styles or tools/png_source.py are newer than the existing file (icons are not in a PNG).
render_png() {
  local source="$1" out="$2" dir="$3"
  if [[ -f "$out" &&
    -z "$(find "$dir" docs/diagrams/_style -name '*.d2' -newer "$out" -print -quit)" &&
    -z "$(find tools/png_source.py -newer "$out" -print -quit)" ]]; then
    return 0
  fi
  "$cache/bin/d2" "$source" "$out"
}

# Link anchors need target="_top": the page embeds each SVG with an object tag.
render_diagrams() {
  local d2="$cache/bin/d2" dir name style png_source
  mkdir -p "$media"
  while read -r dir; do
    name="$(basename "$dir")"
    for style in enterprise sketch; do
      if [[ -f "$dir/$style.d2" ]]; then
        "$d2" "$dir/$style.d2" "$dir/$style.svg"
        py tools/svg_links.py "$dir/$style.svg"
        # Posts carry no logos: with icons.d2 the PNG comes from a copy without the icons import.
        if [[ "$style" == enterprise ]]; then
          png_source="$(py tools/png_source.py "$dir/enterprise.d2" "$here/.cache/png-src")"
        else
          png_source="$(py tools/png_source.py --plain "$dir/$style.d2")"
        fi
        render_png "$png_source" "$media/$name-$style.png" "$dir"
      fi
    done
    if [[ -f "$dir/dark.d2" ]]; then
      png_source="$(py tools/png_source.py --plain "$dir/dark.d2")"
      render_png "$png_source" "$media/$name-dark.png" "$dir"
    fi
  done < <(diagram_dirs)
}

config_for() {
  if [[ "$1" == "ru" ]]; then echo "zensical.toml"; else echo "zensical.$1.toml"; fi
}

stage_site() {
  local lang
  for lang in "${langs[@]}"; do
    py tools/stage.py --repo "$repo" --lang "$lang"
  done
}

write_site_index() {
  local target="${langs[0]}/index.html"
  mkdir -p site
  cat >site/index.html <<HTML
<!doctype html>
<html lang="${langs[0]}">
<head>
<meta charset="utf-8">
<title>Marketplace Lakehouse</title>
<meta http-equiv="refresh" content="0; url=$target">
</head>
<body><a href="$target">$target</a></body>
</html>
HTML
}

build_site() {
  local strict=() lang
  if [[ "$mode" == "check" ]]; then
    strict=(--strict)
  fi
  for lang in "${langs[@]}"; do
    zensical build "${strict[@]}" -f "$(config_for "$lang")"
  done
  write_site_index; write_site_404; write_social_meta
}

check_svg_drift() {
  py tools/check_svg.py --repo "$repo"
}

check_links() {
  local lang
  for lang in "${langs[@]}"; do
    "$cache/bin/lychee" --config lychee.toml --root-dir "$here/site/$lang" "site/$lang"
  done
}

check_svg_links() {
  local lang
  for lang in "${langs[@]}"; do
    py tools/check_svg_links.py "site/$lang"
  done
}

check_typos() {
  "$cache/bin/typos" --config _typos.toml docs tools
}

run_tests() {
  (cd "$repo" && uv run "${offline[@]}" "${uv_env[@]}" --with pytest==9.1.1 \
    python -m pytest -p no:cacheprovider handbook/tests -q)
}

generate_dbt() {
  py tools/dbt_docs.py --repo "$repo" --handbook "$here" --exclude-newer "$exclude_newer"
}

# Defined below the lines the handbook pages cite, so those line numbers stay put.
# GitHub Pages answers an unknown address with the root 404.html at any depth, so the links are
# fixed up by a script: the base is the first path segment unless it is a language root.
write_site_404() {
  local lang
  mkdir -p site
  # The theme writes an English-only 404 per language; Pages never serves them, so drop them.
  for lang in "${langs[@]}"; do
    rm -f "site/$lang/404.html"
  done
  cat >site/404.html <<'HTML'
<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>404: Marketplace Lakehouse</title>
<style>
body { font: 16px/1.5 system-ui, sans-serif; max-width: 36rem; margin: 4rem auto; padding: 0 1rem; }
a { margin-right: 1rem; }
</style>
</head>
<body>
<h1>Страница не найдена</h1>
<p>Такой страницы в справочнике нет. Откройте главную:
<a id="to-ru" href="ru/index.html">Русский</a></p>
<h1>Page not found</h1>
<p>There is no such page in the handbook. Open the home page:
<a id="to-en" href="en/index.html">English</a></p>
<script>
(function () {
  var first = location.pathname.split("/")[1] || "";
  var base = first && first !== "ru" && first !== "en" ? "/" + first + "/" : "/";
  document.getElementById("to-ru").href = base + "ru/index.html";
  document.getElementById("to-en").href = base + "en/index.html";
})();
</script>
</body>
</html>
HTML
}

# Link preview tags for the theme pages and the root redirect.
write_social_meta() { py tools/social_meta.py site; }

total=$SECONDS
if [[ "$mode" == "dbt" ]]; then
  choose_network
  step "dbt docs and lineage" generate_dbt
  echo "build ok (dbt, $((SECONDS - total)) s)"
  exit 0
fi
step "fetch" ./tools/fetch.sh
choose_network
if [[ "$mode" == "serve" ]]; then
  step "stage" stage_site
  step "build site" build_site
  exec python3 -m http.server --bind "${serve_addr%:*}" --directory site "${serve_addr##*:}"
fi
step "render diagrams" render_diagrams
step "stage" stage_site
step "build site" build_site
if [[ "$mode" == "check" ]]; then
  step "diagram drift" check_svg_drift
  step "links (offline)" check_links
  step "links inside SVG" check_svg_links
  step "typos" check_typos
  step "tests" run_tests
fi
echo "build ok ($mode, $((SECONDS - total)) s)"
