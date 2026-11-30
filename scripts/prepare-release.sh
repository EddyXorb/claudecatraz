#!/usr/bin/env bash
# Prepares release <version> (e.g. 0.3.2): bumps pyproject.toml and uv.lock and
# prepends the release's git-cliff section to CHANGELOG.md, replacing any
# Unreleased section. Older sections stay untouched. Commits nothing; curate
# the new section, then commit, tag and push — the tag push drafts the release.
set -euo pipefail

cd "$(dirname "$0")/.."

GIT_CLIFF_VERSION="2.14.2"

usage() { echo "usage: $0 <version>   (X.Y.Z or vX.Y.Z)" >&2; exit 2; }
[ $# -eq 1 ] || usage
tag="$1"
[[ "$tag" =~ ^v?[0-9]+\.[0-9]+\.[0-9]+$ ]] || usage
version="${tag#v}"

if ! git diff --quiet HEAD -- CHANGELOG.md pyproject.toml uv.lock; then
  echo "ERROR: CHANGELOG.md, pyproject.toml or uv.lock has uncommitted changes." >&2
  exit 1
fi
if git rev-parse -q --verify "refs/tags/$tag" >/dev/null; then
  echo "ERROR: tag $tag already exists." >&2
  exit 1
fi
if awk -v tag="$tag" '/^## / && $2 == tag { found = 1 } END { exit !found }' CHANGELOG.md; then
  echo "ERROR: CHANGELOG.md already has a section for $tag." >&2
  exit 1
fi

if command -v git-cliff >/dev/null; then
  cliff=(git-cliff)
else
  cliff=(uvx "git-cliff@$GIT_CLIFF_VERSION")
fi

sed -i "0,/^version = \".*\"/s//version = \"$version\"/" pyproject.toml
uv lock --quiet

tmp="$(mktemp)"
trap 'rm -f "$tmp"' EXIT
awk '/^## /{skip=($2=="Unreleased")} !skip' CHANGELOG.md > "$tmp"
cat "$tmp" > CHANGELOG.md
"${cliff[@]}" --config cliff.toml --unreleased --tag "$tag" \
  --prepend CHANGELOG.md --output /dev/null 2>/dev/null

cat <<EOF
Prepared $tag. Review and curate the new section in CHANGELOG.md, then:

  git commit -am "chore(release): $tag"
  git tag $tag
  git push origin HEAD $tag
EOF
