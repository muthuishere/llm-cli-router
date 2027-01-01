#!/usr/bin/env bash
# Install llm-cli-router as a per-user macOS LaunchAgent (starts at login, restarts on exit).
# Usage: scripts/install-macos-service.sh
# After rebuilding the binary, copy it to ~/.local/bin or re-run this script.
set -euo pipefail

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd -P)
CONFIG="${LLM_ROUTER_CONFIG:-$HOME/.config/llmclirouter/config.yaml}"
BIN="${LLM_ROUTER_BIN:-$HOME/.local/bin/llm-cli-router}"
LABEL="com.muthuishere.llm-cli-router"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
LOGDIR="$HOME/Library/Logs"

[ -f "$CONFIG" ] || { echo "config not found: $CONFIG" >&2; exit 1; }

if [ -x "$ROOT/llm-cli-router" ]; then
  mkdir -p "$(dirname "$BIN")"
  install -m 755 "$ROOT/llm-cli-router" "$BIN"
elif [ ! -x "$BIN" ]; then
  echo "no binary at $ROOT/llm-cli-router and none installed at $BIN; build first: blood build -o llm-cli-router" >&2
  exit 1
fi

mkdir -p "$HOME/Library/LaunchAgents" "$LOGDIR"
python3 - "$PLIST" "$LABEL" "$BIN" "$CONFIG" "$HOME" "$LOGDIR" "${CLAUDE_CONFIG_DIR:-}" <<'PY'
import os, plistlib, sys
plist, label, binary, config, home, logdir, claude_dir = sys.argv[1:]
env = {
    "HOME": home,
    "USER": os.environ.get("USER", os.path.basename(home)),
    "LOGNAME": os.environ.get("LOGNAME", os.environ.get("USER", os.path.basename(home))),
    "PATH": f"{os.path.dirname(binary)}:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin",
}
if claude_dir:
    env["CLAUDE_CONFIG_DIR"] = claude_dir
data = {
    "Label": label,
    "ProgramArguments": [binary, config],
    "RunAtLoad": True,
    "KeepAlive": True,
    "ProcessType": "Background",
    "EnvironmentVariables": env,
    "StandardOutPath": os.path.join(logdir, "llm-cli-router.log"),
    "StandardErrorPath": os.path.join(logdir, "llm-cli-router.err.log"),
}
with open(plist, "wb") as f:
    plistlib.dump(data, f)
PY

uid=$(id -u)
launchctl bootout "gui/$uid/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$uid" "$PLIST"
launchctl enable "gui/$uid/$LABEL"

for i in $(seq 1 30); do
  if curl -fsS --max-time 1 http://127.0.0.1:4141/healthz >/dev/null 2>&1; then
    echo "llm-cli-router service is running (label $LABEL)"
    curl -fsS --max-time 2 http://127.0.0.1:4141/v1/providers || true
    echo
    exit 0
  fi
  sleep 0.2
done
echo "service started but http://127.0.0.1:4141/healthz did not answer; see $LOGDIR/llm-cli-router.err.log" >&2
exit 1
