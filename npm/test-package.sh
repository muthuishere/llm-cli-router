#!/bin/sh
# Smoke-test the npm package: pack, install into a scratch prefix, run the shim.
# Requires a staged binary (node npm/prepare.mjs).
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd -P)
cd "$ROOT"

if [ ! -f npm/vendor/llm-cli-router-darwin-arm64 ]; then
  echo "npm/vendor/llm-cli-router-darwin-arm64 is missing; run: node npm/prepare.mjs" >&2
  exit 1
fi

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

tarball=$(npm pack --pack-destination "$tmp" --silent)
npm install -g --prefix "$tmp/prefix" --no-audit --no-fund --loglevel=error "$tmp/$tarball" >/dev/null

# The binary has no --help flag; a missing config path makes it print its own
# error and exit 2, which proves the JS shim launched the native executable.
set +e
out=$("$tmp/prefix/bin/llm-cli-router" "$tmp/does-not-exist.json" 2>&1)
code=$?
set -e

printf '%s\n' "$out"
if [ "$code" -ne 2 ]; then
  echo "npm package smoke test FAILED: expected exit 2, got $code" >&2
  exit 1
fi
case "$out" in
  *"cannot read the config file"*) ;;
  *)
    echo "npm package smoke test FAILED: shim did not launch the native binary" >&2
    exit 1
    ;;
esac
echo "npm package smoke test passed ($tarball)"
