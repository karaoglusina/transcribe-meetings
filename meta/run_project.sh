#!/bin/zsh

set -euo pipefail

# Repo root, derived from this script's own location (meta/run_project.sh),
# so the launcher is portable and doesn't hardcode a personal home path.
PROJECT_DIR="${0:A:h:h}"
VENV_PYTHON="$PROJECT_DIR/.venv/bin/python"
PORT=5002

while lsof -iTCP:$PORT -sTCP:LISTEN >/dev/null 2>&1; do
  PORT=$((PORT + 1))
done

# --- Tailscale bind host -------------------------------------------------
# Bind to the Tailscale interface so the app is reachable from your phone over
# the tailnet (WireGuard-encrypted, only your own devices) and NOT the local
# WiFi LAN. Falls back to localhost if Tailscale isn't running. HOST/PORT are
# passed to app.py as env vars; debug stays OFF (see app.py).
TAILSCALE_BIN=$(command -v tailscale || echo /usr/local/bin/tailscale)
HOST=$("$TAILSCALE_BIN" ip -4 2>/dev/null | head -1) || HOST=""
if [[ -z "$HOST" ]]; then
  echo "⚠️  Tailscale IP not found — falling back to 127.0.0.1 (this Mac only)."
  HOST="127.0.0.1"
fi

if command -v uv >/dev/null 2>&1; then
  APP_CMD="HOST=$HOST PORT=$PORT uv run python app.py"
elif [[ -x "$VENV_PYTHON" ]]; then
  APP_CMD="HOST=$HOST PORT=$PORT \"$VENV_PYTHON\" app.py"
else
  echo "Could not find 'uv' in PATH or Python in: $VENV_PYTHON"
  echo "Run: cd \"$PROJECT_DIR\" && uv sync"
  exit 1
fi

osascript <<APPLESCRIPT
tell application "iTerm2"
  activate
  create window with default profile
  tell current session of current window
    write text "cd \"$PROJECT_DIR\"; $APP_CMD"
  end tell
end tell
APPLESCRIPT

echo "Started whisper-transcribe in iTerm2 on http://$HOST:$PORT"
if [[ "$HOST" != "127.0.0.1" ]]; then
  HOSTSHORT=$(scutil --get LocalHostName 2>/dev/null) || HOSTSHORT=""
  echo "  📱 On your phone (Tailscale): http://$HOST:$PORT"
  [[ -n "$HOSTSHORT" ]] && echo "     or via MagicDNS: http://$HOSTSHORT:$PORT"
fi
