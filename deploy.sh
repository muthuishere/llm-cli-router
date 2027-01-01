#!/usr/bin/env bash
# One script to check, build, release, publish docs and onboard npm for llm-cli-router.
# Safe to re-run: tag/release/pages are updated in place; npm onboarding follows the
# npm-onboarding skill (first publish once interactively, then CI via trusted publishing).
set -euo pipefail

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)
cd "$ROOT"

REPO="${REPO:-muthuishere/llm-cli-router}"
PACKAGE=$(node -p 'require("./package.json").name')
TAG="${TAG:-v$(node -p 'require("./package.json").version')}"
FIRST_VERSION="${FIRST_VERSION:-0.0.1}"
NPM_ONBOARD="${NPM_ONBOARD:-$HOME/.agents/skills/npm-onboarding/scripts/npm-onboard.sh}"
SKIP_NPM="${SKIP_NPM:-0}"

say() { printf '\n== %s\n' "$*"; }

say "check tools"
for tool in blood node npm gh git; do
  command -v "$tool" >/dev/null 2>&1 || { echo "missing tool: $tool" >&2; exit 1; }
done
[ -f "$NPM_ONBOARD" ] || { echo "npm-onboarding skill script not found: $NPM_ONBOARD" >&2; exit 1; }

say "check, test and build"
blood pkg fetch
blood check
blood lint
blood test
blood build -o llm-cli-router

say "stage and smoke-test the npm package"
node npm/prepare.mjs
npm pack --dry-run
sh npm/test-package.sh

say "make the repository public"
visibility=$(gh repo view "$REPO" --json visibility -q .visibility)
if [ "$visibility" != "PUBLIC" ]; then
  gh repo edit "$REPO" --visibility public --accept-visibility-change-consequences
fi

say "enable GitHub Pages from /docs on main"
pages_url="https://$(gh repo view "$REPO" --json owner -q .owner.login).github.io/$(basename "$REPO")/"
if gh api "repos/$REPO/pages" >/dev/null 2>&1; then
  gh api --method PUT "repos/$REPO/pages" \
    -f "source[branch]=main" -f "source[path]=/docs" -f "build_type=legacy" >/dev/null
else
  gh api --method POST "repos/$REPO/pages" \
    -f "source[branch]=main" -f "source[path]=/docs" -f "build_type=legacy" >/dev/null
fi
echo "Pages: $pages_url"

if [ "$SKIP_NPM" != "1" ]; then
  say "npm onboarding (skill: npm-onboarding)"
  bash "$NPM_ONBOARD" check --dir "$ROOT"

  if npm view "$PACKAGE" version >/dev/null 2>&1; then
    echo "$PACKAGE is already on npm; skipping first publish."
  else
    echo "First publish runs once in this terminal; npm itself asks for sign-in and 2FA."
    echo "After it, the trusted publisher is set for workflow release.yml, environment npm."
    bash "$NPM_ONBOARD" first --dir "$ROOT" --version "$FIRST_VERSION" --yes
  fi

  say "tag and release $TAG"
  git tag -f "$TAG"
  git push -f origin "$TAG"
  sleep 3
  run_id=$(gh run list --repo "$REPO" --workflow release.yml --limit 1 --json databaseId -q '.[0].databaseId' 2>/dev/null || true)
  if [ -z "$run_id" ]; then
    gh workflow run release.yml --repo "$REPO" -f "tag=$TAG"
    sleep 5
    run_id=$(gh run list --repo "$REPO" --workflow release.yml --limit 1 --json databaseId -q '.[0].databaseId')
  fi
  gh run watch "$run_id" --repo "$REPO" --exit-status

  say "verify npm release"
  bash "$NPM_ONBOARD" verify --dir "$ROOT" --version "${TAG#v}" --wait 600
else
  say "SKIP_NPM=1: npm onboarding and release workflow skipped"
fi

say "done"
gh release view "$TAG" --repo "$REPO" --json url,tagName -q '"release: \(.url) (\(.tagName))"' || true
echo "Pages:   $pages_url"
echo "Repo:    https://github.com/$REPO"
