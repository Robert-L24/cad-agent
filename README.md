# cad-agent: an AI mechanical designer for FreeCAD, in one Docker image

You describe a part or an assembly, and the agent builds it in FreeCAD 26.3:
- parametric bodies;
- assembly joints;
- standard screws, nuts and washers;
- an interference check;
- a STEP export.

Results land in your folder.

The agent is Claude Code by default; opencode is available for other models. It talks to FreeCAD through the [Robust MCP](https://github.com/spkane/freecad-addon-robust-mcp-server) server (0.8.0), which provides about 170 tools.

## Start
```bash
cd ~/my-designs        # the only folder the agent can see
docker run -it --rm -e ANTHROPIC_API_KEY -v "$PWD":/work cad-agent
```
- **Where you chat:** right there in your terminal.
- `/exit` (or Ctrl+D twice) stops everything.
- **What you get:** designs are saved to `./designs/` as `.FCStd` and `.step` files. Open them in FreeCAD 26.3 on your computer; install the Fasteners workbench there too, so screws show up as real fasteners. After the agent changes a design, reopen it there (File → Revert).
- **One-shot run:** `docker run --rm -e ANTHROPIC_API_KEY -v "$PWD":/work cad-agent -p "design a pillow block for a 608 bearing"`

**Getting the image:**
- If you were sent a file: `docker load < cad-agent.tar.gz`
- To build it from this folder: `docker build -t cad-agent .`

## Continue later
Chats are saved in your folder, under `.sessions/`, so they survive a restart and anyone who opens the same folder can pick them up:
```bash
docker run -it --rm -e ANTHROPIC_API_KEY -v "$PWD":/work cad-agent --continue   # last chat
docker run -it --rm -e ANTHROPIC_API_KEY -v "$PWD":/work cad-agent --resume     # pick one
```
- FreeCAD itself starts empty each time. The agent reopens the files in `designs/` before it carries on.
- `.sessions/` holds full chat transcripts. Keep it private, and add it to `.gitignore` if the folder is a git repository.

## Choosing the model
| You have | Add to `docker run` |
|---|---|
| An Anthropic API key | `-e ANTHROPIC_API_KEY` |
| A Claude Pro or Max plan | `-e CLAUDE_CODE_OAUTH_TOKEN`. Get the token once with `claude setup-token`. |
| A different Claude model | add `-e MODEL=claude-sonnet-5-5` (or any Claude model name) |
| GPT, Gemini, a local model, others | `-e AGENT=opencode -e MODEL=<provider>/<model>` plus that provider's key, e.g. `-e AGENT=opencode -e MODEL=openai/gpt-5 -e OPENAI_API_KEY` |

Claude models are the tested path. Other models vary a lot in how well they drive many CAD tools.

## Parts from the internet
The agent has web search, can read web pages, and has a shell with `curl`. There's no special "download part" tool; it combines these:
1. It finds the manufacturer's STEP file.
2. It downloads the file to `parts/`.
3. It imports the file with `import_step` and checks its size against the datasheet.

Many part portals (McMaster-Carr, Misumi, TraceParts) need a login, which the agent can't do. Download the file yourself into `parts/` and tell the agent its name. Standard screws, nuts and washers don't need downloading: the built-in Fasteners workbench generates them.

## Live mode: watch it build in your own FreeCAD
Use this if you'd rather see every change live, at full speed, in FreeCAD on your computer:
1. Install FreeCAD 26.3.
2. Install the [Robust MCP Bridge 0.8.0 workbench](https://github.com/spkane/freecad-addon-robust-mcp-server/releases/tag/robust-mcp-workbench-v0.8.0), which must match the image's server version.
3. Pair it once with `freecad-mcp --pair-bridge`.
4. Click **Start MCP Bridge** in FreeCAD.
5. Run:
```bash
docker run -it --rm -e ANTHROPIC_API_KEY -v "$PWD":/work -e HOST_WORK="$PWD" \
  -v ~/.freecad-robust-mcp/bridge-credential.json:/run/bridge-credential.json:ro cad-agent
```
Live mode is **not a sandbox**: the agent drives your own FreeCAD.
- **Approvals:** the 0.8 bridge asks you in FreeCAD before every file open, save, import or export. Read the dialog before you allow it.
- **Python is off by default**, so assemblies are placed by position rather than joints. To allow it, add `-e FREECAD_ALLOW_UNSAFE_CODE=true`; FreeCAD then shows you each piece of Python for approval first.

Use the default mode for work you don't want touching your machine.

## Add your own skills and tools
Everything goes in your mounted folder, so no rebuild is needed. Restart the container to load changes.

| Add | Where | Format |
|---|---|---|
| Skill (know-how, checklists, company standards) | `.claude/skills/<name>/SKILL.md` | Markdown with a `name:` and `description:` header. See `agent/skills/` for examples. |
| Tool (a new action in FreeCAD) | `tools/<name>.py` | An async Python function with `@mcp.tool()`. Copy `agent/tools/interference.py`. It's loaded into the same MCP server as the built-in tools. |
| Standing instructions | `CLAUDE.md` | Plain markdown. Both agents read it. |

A broken tool file is skipped with a message; it doesn't stop the other tools. To make a skill or tool part of the image for everyone, put it in `agent/skills/` or `agent/tools/` and rebuild.

## What the agent can reach
- **Default mode:** the container and your mounted folder only. It has normal internet access, which it needs for the AI provider and for finding parts. It runs without permission prompts, because the container is the sandbox.
- Web pages the agent reads could try to mislead it. In this mode the damage is limited to the container and your folder.
- The bridge pairing secret is generated fresh in every container.
- **Live mode:** see the warning above.

## Share it
- **Same CPU type as you:** `docker save cad-agent | gzip > cad-agent.tar.gz`, then send the file.
- **Both Apple Silicon and Intel/Linux:** push a multi-arch image to a registry, and the recipient just runs `docker run … <registry>/cad-agent`:
  ```bash
  docker buildx build --platform linux/arm64,linux/amd64 -t <registry>/cad-agent --push .
  ```

## Check it works
```bash
docker run --rm cad-agent selftest
```
This starts FreeCAD, loads all tools and runs the interference check on a test assembly. It needs no API key.

## Updating versions
The FreeCAD, Robust MCP and Fasteners versions are `ARG`s at the top of the `Dockerfile`. The two add-on downloads are checked against SHA-256 checksums: update the checksum together with the version, then run the selftest.

## Layout
```
Dockerfile                      FreeCAD 26.3 (conda-forge) + Robust MCP 0.8.0 + Fasteners + Claude Code + opencode
agent/entrypoint.sh             starts FreeCAD on a virtual screen (or connects to yours), then the agent
agent/server.py                 the MCP server plus tools/*.py and /work/tools/*.py
agent/AGENTS.md                 the agent's built-in instructions
agent/skills/                   built-in skills: freecad-assembly, fasteners, mechanical-design-rules
agent/tools/interference.py     built-in tool, and the example to copy
agent/tests/smoke.py            the selftest
```

**Limits:**
- On Linux hosts, the mounted folder must be writable by uid 1000.
- The image is about 5–6 GB on disk, mostly FreeCAD.
