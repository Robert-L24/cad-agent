#!/bin/bash
# Start FreeCAD (or connect to the host's), then hand the terminal to the agent.
set -euo pipefail
MCP=/opt/mcp/bin
LIVE_CRED=/run/bridge-credential.json  # mounted only in live mode

if [ -f "$LIVE_CRED" ]; then
  # Live mode: drive the FreeCAD running on the host. Not a sandbox, see README.
  [ -n "${HOST_WORK:-}" ] || { echo 'Live mode needs -e HOST_WORK="$PWD" (your folder, as the host sees it).' >&2; exit 1; }
  export FREECAD_SOCKET_HOST="${FREECAD_HOST:-host.docker.internal}"
  export FREECAD_ALLOW_UNSAFE_CODE="${FREECAD_ALLOW_UNSAFE_CODE:-false}"  # opt in: bridge 0.8 asks you per call
  eval "$("$MCP/python" -c 'import json,sys; c=json.load(open(sys.argv[1])); print("export FREECAD_BRIDGE_CLIENT_ID=%s FREECAD_BRIDGE_SECRET=%s" % (c["client_id"], c["secret"]))' "$LIVE_CRED")"
  # FreeCAD runs on the host, where /work does not exist: tell the agent the host path.
  { cat /opt/cad-agent/AGENTS.md; printf '\n## Live mode\nFreeCAD runs on the host. Your /work folder is `%s` there: use that path in every FreeCAD tool call that reads or writes a file (open, save, import, export). Use /work in your own shell. The user may have to approve file operations in FreeCAD; if one is denied, ask them instead of retrying.\n' "$HOST_WORK"; } > ~/AGENTS.live.md
  ln -sf ~/AGENTS.live.md ~/.claude/CLAUDE.md && ln -sf ~/AGENTS.live.md ~/.config/opencode/AGENTS.md
else
  export FREECAD_ALLOW_UNSAFE_CODE=true
  [ -f ~/.freecad-robust-mcp/bridge-credential.json ] || "$MCP/freecad-mcp" --pair-bridge >/dev/null
  xvfb-run -a -s "-screen 0 1600x1000x24" /opt/freecad/bin/freecad \
    /opt/freecad/Mod/RobustMCPBridge/freecad/RobustMCPBridge/freecad_mcp_bridge/startup_bridge.py \
    >/tmp/freecad.log 2>&1 &
fi

echo "Waiting for FreeCAD..." >&2
for _ in $(seq 90); do "$MCP/freecad-mcp" --check >/dev/null 2>&1 && break; sleep 1; done
"$MCP/freecad-mcp" --check >/dev/null 2>&1 || {
  echo "FreeCAD bridge did not come up." >&2; tail -40 /tmp/freecad.log 2>/dev/null >&2; exit 1; }

mkdir -p /work/designs /work/tools /work/.claude/skills /work/.sessions/claude /work/.sessions/opencode
[ "${1:-}" = selftest ] && exec "$MCP/python" /opt/cad-agent/tests/smoke.py

# Chats live in the mounted folder, so `--continue` / `/resume` work after a restart.
ln -sfn /work/.sessions/claude ~/.claude/projects
mkdir -p ~/.local/share && ln -sfn /work/.sessions/opencode ~/.local/share/opencode

if [ "${AGENT:-claude}" = opencode ]; then
  [ -n "${MODEL:-}" ] || { echo "AGENT=opencode needs MODEL=provider/model, e.g. openai/gpt-5" >&2; exit 1; }
  exec opencode --standalone "$@"  # model comes from opencode.json via {env:MODEL}
fi
# The home folder is fresh each run: skip Claude Code's first-run screens (theme, key approval, trust).
"$MCP/python" - <<'EOF'
import json, os, pathlib
path = pathlib.Path.home() / ".claude.json"
cfg = json.loads(path.read_text()) if path.exists() else {}
key = os.environ.get("ANTHROPIC_API_KEY", "")
cfg["hasCompletedOnboarding"] = True
cfg.setdefault("theme", "dark")
if key:
    cfg.setdefault("customApiKeyResponses", {"approved": [], "rejected": []})["approved"].append(key[-20:])
cfg.setdefault("projects", {}).setdefault("/work", {}).update(
    hasTrustDialogAccepted=True, hasCompletedProjectOnboarding=True)
path.write_text(json.dumps(cfg))
EOF
exec claude --dangerously-skip-permissions --mcp-config /opt/cad-agent/mcp.json ${MODEL:+--model "$MODEL"} "$@"
