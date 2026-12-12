# cad-agent: an AI mechanical designer for FreeCAD

Describe a part or an assembly, and the agent designs it in FreeCAD 26.3, then proves it with calculations and simulations. Everything runs in one Docker image. The agent can only see the folder you start it in.

It works in three stages, and asks before moving to the next one:
1. **Preliminary:** quick concepts and mechanisms, first-order sizing. You get a concept model and `summary.md`.
2. **Detailed:** final geometry, stock parts, fasteners, cited materials, sizing (Shigley), FEA, tolerance stack-ups. You get the model, a STEP file and `report.md`.
3. **Manufacturing-ready:** DFM fixes, a tolerance table per part, STEP/STL per part, BOM with cost. You get a `manufacturing/` folder.

Before modelling, it writes down the requirements and asks about what's missing. It also looks for parts to reuse.

## 1. Get the image
- **From a file:** `docker load < cad-agent.tar.gz`
- **From this repo:** `docker build -t cad-agent .`
- **Check it works:** `docker run --rm cad-agent selftest`. It starts FreeCAD and runs every tool once, including an FEA compared with a hand calculation. No AI account is needed for the check.

## 2. Choose the AI model
Set the login once in your shell, then add the flag from the last column to `docker run`.

| You have | Set up once | Add to `docker run` |
|---|---|---|
| Claude Pro or Max plan | run `claude setup-token`, then `export CLAUDE_CODE_OAUTH_TOKEN=<token>` | `-e CLAUDE_CODE_OAUTH_TOKEN` |
| Anthropic API key | `export ANTHROPIC_API_KEY=<key>` | `-e ANTHROPIC_API_KEY` |
| OpenAI API key | `export OPENAI_API_KEY=<key>` | `-e AGENT=opencode -e MODEL=openai/gpt-5 -e OPENAI_API_KEY` |
| Google Gemini API key | `export GOOGLE_GENERATIVE_AI_API_KEY=<key>` | `-e AGENT=opencode -e MODEL=google/<model> -e GOOGLE_GENERATIVE_AI_API_KEY` |
| OpenRouter key (many models) | `export OPENROUTER_API_KEY=<key>` | `-e AGENT=opencode -e MODEL=openrouter/<model> -e OPENROUTER_API_KEY` |

- **A specific Claude model:** also add `-e MODEL=claude-sonnet-5-5`, or any Claude model name.
- **Recommended:** Claude is the tested path. Other models vary a lot in how well they drive many CAD tools; they run through [opencode](https://opencode.ai) instead of Claude Code.

The commands below use the Claude plan. For another model, swap in its flags.

## 3. Run it
### Default mode: FreeCAD inside the container
```bash
mkdir -p ~/cad-work && cd ~/cad-work          # the only folder the agent can see
docker run -it --rm -e CLAUDE_CODE_OAUTH_TOKEN -v "$PWD":/work cad-agent
```
1. Chat in the terminal. Start with something like *"Quick concepts for a wall bracket for a 5 kg shelf"*.
2. Results land in `~/cad-work/designs/<name>/`. Open `<name>.FCStd` in FreeCAD on your computer. After the agent changes it, use File → Revert.
3. `/exit` stops everything.

| To | Do |
|---|---|
| Continue the last chat | add `--continue` to the end of the same command, in the same folder |
| Pick an earlier chat | add `--resume` |
| Run one request without chatting | `docker run --rm -e CLAUDE_CODE_OAUTH_TOKEN -v "$PWD":/work cad-agent -p "design a pillow block for a 608 bearing"` |
| Run on Windows (PowerShell) | write `"${PWD}:/work"` instead of `"$PWD":/work`, and use the amd64 image (see *Share it*) |

FreeCAD in the container starts empty each time; the agent reopens its files from `designs/`. Chats are saved in `.sessions/` in your folder. Keep that private: it holds full transcripts.

### Live mode: watch it build in your own FreeCAD
1. Install FreeCAD 26.3 and the [Robust MCP Bridge 0.8.0 workbench](https://github.com/spkane/freecad-addon-robust-mcp-server/releases/tag/robust-mcp-workbench-v0.8.0). The version must match the image.
2. Pair it once: `freecad-mcp --pair-bridge`.
3. In FreeCAD, click **Start MCP Bridge**.
4. Run, from your work folder:
   ```bash
   docker run -it --rm -e CLAUDE_CODE_OAUTH_TOKEN -v "$PWD":/work -e HOST_WORK="$PWD" \
     -v ~/.freecad-robust-mcp/bridge-credential.json:/run/bridge-credential.json:ro cad-agent
   ```

Live mode is **not a sandbox**: the agent drives your own FreeCAD.
- FreeCAD asks you before every file open, save, import or export. Read each request before you allow it.
- Python is off, so the agent places assembly parts by position instead of joints. To allow Python, add `-e FREECAD_ALLOW_UNSAFE_CODE=true`. FreeCAD then shows you each script for approval.

## What you get
Each design gets its own folder, `designs/<name>/`, containing:
- `status.md`: the stage, the decisions and what's next;
- `requirements.md`;
- `<name>.FCStd` and `<name>.step`;
- `summary.md` (stage 1) or `report.md` (stages 2–3), with PASS/FAIL against each requirement;
- `calcs/` and `fea/`: the scripts and results behind every number, including `calcs/materials.csv` with a source for each material value;
- `manufacturing/` (stage 3).

**Parts:** downloaded and reused parts go in `parts/`, listed in `parts/catalog.md`. Portals that need a login, such as McMaster-Carr, Misumi and TraceParts, are a manual step. The agent gives you the part numbers and links, you save the STEP files in `parts/`, and the agent catalogues them.

## What the agent can do
| Capability | Tool |
|---|---|
| CAD modelling and assembly | ~170 FreeCAD tools |
| Interference check | `check_interference` |
| Find parts to reuse in your folder | `find_parts` |
| FEA, static and modal | `run_fea` |
| Bolts, shafts, bearings, springs, welds, gears | `size_machine_element` |
| Tolerance stack-up | `tolerance_stackup` |
| Material selection | `rank_materials` |
| Pressure drop, heat transfer, fluid properties | `thermal_fluids` |
| DFMEA and BOM cost | `review_tables` |
| Report figures | `mechanics_plot` |
| Linkage synthesis and checks | `synthesize_linkage`, `check_linkage` |

**Not available yet:** CFD, contact or nonlinear FEA, dynamics, 2-D drawings. When a check needs one of these, the agent says so and uses a conservative fallback.

No material property tables are built in. The agent looks up each value from a reliable source and records the URL and date.

## Add your own tools and skills
Put them in your work folder, then restart the container. No rebuild is needed.
```
tools/cfd.py                  a tool: copy agent/tools/fea.py (runs a program) or interference.py (acts in FreeCAD)
tools/cfd/solve.py            the program it runs
.claude/skills/cfd/SKILL.md   when and how the agent should use it
CLAUDE.md                     standing instructions (optional)
```
To make one part of the image for everyone, put it in `agent/tools/` or `agent/skills/` and rebuild. The agent also suggests new tools when a script it wrote would help again.

## Safety
- **Default mode:** the agent sees only the container and your folder. It has internet access, for the AI service and for finding parts. It runs without permission prompts, because the container is the sandbox.
- **Live mode:** it drives your FreeCAD (see above).

## Share it
- **Same kind of computer as yours:** `docker save cad-agent | gzip > cad-agent.tar.gz`, then send the file.
- **For Intel/AMD PCs (most Windows and Linux machines), from a Mac:**
  ```bash
  docker buildx build --platform linux/amd64 -t cad-agent -o type=docker,dest=cad-agent-amd64.tar .
  gzip cad-agent-amd64.tar
  ```
  This writes the file directly and leaves your own image alone.
- **Both at once, through a registry:** `docker buildx build --platform linux/arm64,linux/amd64 -t <registry>/cad-agent --push .`

## For maintainers
- **Versions:** FreeCAD, CoolProp, Robust MCP and Fasteners are `ARG`s at the top of the `Dockerfile`. Update a download's SHA-256 together with its version, then run the selftest.
- **Layout:**
  - `agent/entrypoint.sh` starts FreeCAD, then the agent;
  - `agent/AGENTS.md` holds the agent's instructions;
  - `agent/tools/` has one file per tool;
  - `agent/skills/` holds our skills plus 11 from [BaratiLab/mechanical-engineering-skills](https://github.com/BaratiLab/mechanical-engineering-skills) (see `agent/THIRD_PARTY_NOTICES.md`);
  - `agent/tests/smoke.py` is the selftest.
- **Limits:**
  - The image is about 6 GB.
  - On Linux, the work folder must be writable by uid 1000.
  - FEA is linear-elastic, one solid, no contact.
