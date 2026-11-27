#!/usr/bin/env bash
# Download the pinned tools and browser scripts listed in versions.txt into a user cache
# outside the repository. SHA256 is verified before anything is stored; reruns are no-ops.
# Cache dir: $HANDBOOK_CACHE, else ${XDG_CACHE_HOME:-$HOME/.cache}/lakehouse-handbook.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
versions="${HANDBOOK_VERSIONS:-$here/versions.txt}"
cache="${HANDBOOK_CACHE:-${XDG_CACHE_HOME:-$HOME/.cache}/lakehouse-handbook}"
mkdir -p "$cache/dl" "$cache/bin" "$cache/vendor" "$cache/stamps"

work="$(mktemp -d "$cache/tmp.XXXXXX")"
trap 'rm -rf "$work"' EXIT

fetched=0
while read -r name kind sha dest url member; do
  case "$name" in "" | \#*) continue ;; esac
  stamp="$cache/stamps/$name-$sha"
  # The stamp holds the sha256 of the installed file: a changed or replaced file is fetched again.
  if [[ -f "$stamp" && -f "$cache/$dest" ]] &&
    [[ "$(sha256sum "$cache/$dest" | cut -d' ' -f1)" == "$(cat "$stamp")" ]]; then
    continue
  fi
  archive="$cache/dl/$(basename "$url")"
  if [[ ! -f "$archive" ]] || ! echo "$sha  $archive" | sha256sum -c --quiet - 2>/dev/null; then
    echo "fetch: downloading $name"
    curl --fail --silent --show-error --location --output "$work/download" "$url"
    actual="$(sha256sum "$work/download" | cut -d' ' -f1)"
    if [[ "$actual" != "$sha" ]]; then
      echo "fetch: SHA256 mismatch for $name: expected $sha, got $actual" >&2
      exit 1
    fi
    mv "$work/download" "$archive"
  fi
  mkdir -p "$(dirname "$cache/$dest")"
  if [[ "$kind" == "tar" ]]; then
    tar -xzf "$archive" -C "$work" "$member"
    install -m 0755 "$work/$member" "$cache/$dest"
  else
    install -m 0644 "$archive" "$cache/$dest"
  fi
  find "$cache/stamps" -name "$name-*" -delete
  sha256sum "$cache/$dest" | cut -d' ' -f1 >"$stamp"
  fetched=$((fetched + 1))
done <"$versions"

echo "fetch: ok ($fetched new, cache $cache)"
