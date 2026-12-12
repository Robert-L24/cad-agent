# cad-agent: an AI mechanical designer for FreeCAD, in one Docker image

You describe a part or an assembly, and the agent engineers it in FreeCAD 26.3. It works in three stages, and checks with you before moving from one to the next:

| Stage | What happens | You get |
|---|---|---|
| **1. Preliminary design** | Quick concepts and mechanism iterations: simple bodies, motion and range of travel, first-order sizing of the critical parts | A concept model, screenshots, `summary.md` |
| **2. Detailed design** | Final geometry, stock parts, fasteners and fits, materials with cited data, sizing against every failure mode (Shigley), FEA, tolerance stack-ups, interference check | The model and STEP, `report.md` tracing every requirement to the calculation or simulation that proves it |
| **3. Manufacturing-ready** | DFM review with the changes applied, tolerances and fits per part, STEP/STL per part, BOM with cost and lead time | A `manufacturing/` folder and the final report |

- **Which stage:** the agent works out the stage from your request. "Try a few gripper mechanisms" starts at stage 1. "Here's my concept, detail it" starts at 2.
- **How deep:** it works only as deep as the stage needs, so quick iterations stay quick.
- **Before any CAD:** it captures the requirements: usage, functional requirements, load cases, life and reliability, cost and volume, constraints. It asks you about whatever is missing for the current stage.
- **Reuse first:** it looks for parts in your folder and for stock parts on the web before modelling anything new.

Results land in your folder.

The agent is Claude Code by default; opencode is available for other models. It talks to FreeCAD through the [Robust MCP](https://github.com/spkane/freecad-addon-robust-mcp-server) server (0.8.0), which provides about 170 tools.

## Start
```bash
cd ~/my-designs        # the only folder the agent can see
docker run -it --rm -e ANTHROPIC_API_KEY -v "$PWD":/work cad-agent
```
- **Where you chat:** right there in your terminal.
- `/exit` (or Ctrl+D twice) stops everything.
- **What you get:** one folder per design, `./designs/<name>/`, containing:
  - `status.md`: the current stage, the decisions made and what's next;
  - `requirements.md`: the design brief;
  - `<name>.FCStd` and `<name>.step`: the model;
  - `summary.md` (stage 1) or `report.md` (stages 2–3): the results, with PASS/FAIL against each requirement;
  - `calcs/` and `fea/`: the tool outputs and scripts, including `calcs/materials.csv` with a source for every material value;
  - `manufacturing/` (stage 3).

  Open the model in FreeCAD 26.3 on your computer. Install the Fasteners workbench there too, so screws show up as real fasteners. After the agent changes a design, reopen it there (File → Revert).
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

## Reusing parts
Before modelling a part, the agent looks for one to reuse, in this order:
1. Parts and earlier designs anywhere in your folder, found with the `find_parts` tool.
2. Stock parts:
   - screws, nuts and washers from the built-in Fasteners workbench;
   - other catalogue parts from the web: bearings, rails, motors, couplings, extrusions, and so on.
3. A stock part, modified.

It models a new part only when none of these fits. The report's BOM marks every part as reused, bought or made.

**The parts catalogue, `parts/catalog.md`,** is how the agent knows what a file is. A STEP file stores only a name (often a part number), and nothing about purpose, ratings or supplier.
- **Format:** one section per file. Its heading is the path; the bullets give what it is, part number, source, key data, material, interfaces and status. The format is in `agent/skills/parts-catalog/SKILL.md`.
- **Who writes it:** the agent adds an entry whenever it downloads a part or finishes a design stage. You can add entries for parts you already have.
- **What `find_parts` searches:**
  - the catalogue;
  - the names stored inside STEP and FreeCAD files;
  - each file's measured size: bounding box, volume, bore and shaft diameters. Measurements are cached in `parts/.scan-cache.json`.
- **Files without an entry:** the agent identifies them from their names and size, or by importing them and looking. It then writes an entry for you to confirm.

There's no special "download part" tool. For web parts the agent uses web search, reads pages, and has a shell with `curl`:
1. It finds the manufacturer's STEP file.
2. It downloads the file to `parts/`.
3. It imports the file with `import_step` and checks its size against the datasheet.

Many part portals (McMaster-Carr, Misumi, TraceParts) need a login, which the agent can't do. Download the file yourself into `parts/` and tell the agent its name.

## Material data
No material property tables ship with the image. The agent fetches each value from a reliable source and records it, with the URL and date, in the design's `calcs/materials.csv`:
- producer and mill datasheets;
- ASM and MatWeb;
- SteelNumber;
- CAMPUS for plastics;
- the maker's datasheet for printing filaments.

The list and the rules are in `agent/skills/material-data/SKILL.md`. For example, it uses specification minimums for strength checks, and the build direction for printed parts.
- Some of these sites block automated access. The agent then looks for the producer's datasheet PDF, or asks you for one.
- The bolt property classes (ISO 898-1), weld electrode classes and spring-wire constants inside the sizing calculator stay built in. These are standard definitions rather than looked-up data.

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

## What the agent can do
Every tool is one file in `agent/tools/`. The skill next to it holds the know-how: when to use the tool, and how to check its result.

| Capability | Tool (file in `agent/tools/`) | Skill |
|---|---|---|
| CAD modelling and assembly | ~170 FreeCAD tools (Robust MCP server) | freecad-assembly, fasteners |
| Interference check | `check_interference` (interference.py) | freecad-assembly |
| Find parts to reuse | `find_parts` (parts.py, scanner in parts/) | parts-catalog |
| FEA, static and modal | `run_fea` (fea.py) | quick-fea |
| Bolts, shafts, bearings, springs, welds, gears (Shigley) | `size_machine_element` (machine_elements.py) | machine-element-sizing |
| Tolerance stack-up | `tolerance_stackup` (tolerance_stackup.py) | tolerance-stackup |
| Material selection (Ashby) | `rank_materials` (materials.py) | material-selection |
| Pressure drop, heat exchangers, fins, fluid properties | `thermal_fluids` (thermal_fluids.py) | thermal-fluids-calc |
| DFMEA ranking and BOM cost roll-up | `review_tables` (design_review.py) | design-review-package |
| Report figures: beam diagrams, Mohr's circle, S–N curves | `mechanics_plot` (mechanics_plots.py) | mechanics-visuals |
| Linkages that trace a path | `synthesize_linkage`, `check_linkage` (linkage.py) | linkage-synthesis |
| Material properties from cited sources | no tool: web search and fetch | material-data |
| Calculation reports, DFM review, drawing and GD&T review | no tool: know-how only | engineering-calc-report, dfm-review, drawing-gdt-review |

**Not available yet:** CFD, contact or nonlinear FEA, dynamic or multibody simulation, and 2-D drawings (the MCP server has no TechDraw tools). When a check needs one of these, the agent says so in its report and uses a conservative fallback.

The code behind the calculation tools lives in the skill folders. It is unchanged from upstream, so newer versions can be copied over it.

From [BaratiLab/mechanical-engineering-skills](https://github.com/BaratiLab/mechanical-engineering-skills), we left out:
- the CAD generators, which overlap with FreeCAD: CadQuery, Query2CAD and sketch-to-CAD;
- the additive-manufacturing research skills (LPBF, melt pool, SLS, print monitoring), the CFD skill (needs OpenFOAM), and the teaching and teardown skills. These need large extra installs such as PyTorch, OpenFOAM or Thermo-Calc, or are outside assembly design.

## Add your own tools and skills
Everything goes in your mounted folder, so no rebuild is needed. Restart the container to load changes.

**A new capability is a tool plus a skill.** For example, CFD:
```
tools/cfd.py                  the tool. Copy agent/tools/fea.py and change the name, the description and the script path
tools/cfd/solve.py            the program the tool runs (files in subfolders aren't loaded as tools)
.claude/skills/cfd/SKILL.md   when to use run_cfd, how to set up a case, and how to check the result
```
- A tool that acts in FreeCAD instead of running a program: copy `agent/tools/interference.py`.
- If the program needs software the image doesn't have (OpenFOAM for CFD, for example), add it to the `Dockerfile` and rebuild.
- `CLAUDE.md` in your folder holds standing instructions. Both agents read it.

A broken tool file is skipped with a message; it doesn't stop the other tools. To make a tool or skill part of the image for everyone, put it in `agent/tools/` or `agent/skills/` and rebuild. The agent also suggests new tools itself, when a script it wrote would be useful again.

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
This checks the image without an API key:
- It starts FreeCAD, loads all tools, and runs the interference check on a test assembly.
- It calls every engineering tool once, including `find_parts` and a material ranking from a cited-source file.
- It runs an FEA of a cantilever and compares it with the hand calculation.

## Updating versions
The FreeCAD, CoolProp, Robust MCP and Fasteners versions are `ARG`s at the top of the `Dockerfile`. The two add-on downloads are checked against SHA-256 checksums: update the checksum together with the version, then run the selftest.

## Layout
```
Dockerfile                      FreeCAD 26.3 (conda-forge) + Robust MCP 0.8.0 + Fasteners + Claude Code + opencode
agent/entrypoint.sh             starts FreeCAD on a virtual screen (or connects to yours), then the agent
agent/server.py                 the MCP server plus tools/*.py and /work/tools/*.py
agent/AGENTS.md                 the agent's built-in instructions
agent/skills/                   built-in skills: freecad-assembly, fasteners, parts-catalog and material-data (ours),
                                plus 11 engineering skills from BaratiLab/mechanical-engineering-skills
                                (see THIRD_PARTY_NOTICES.md)
agent/THIRD_PARTY_NOTICES.md    where the BaratiLab skills come from, their MIT license, and what was changed
agent/tools/                    one file per tool: interference.py (FreeCAD example), fea.py (example of a tool
                                that runs a program; its script is in a subfolder, like parts.py and parts/), and the
                                other calculation tools. _run.py is their shared helper.
agent/tests/smoke.py            the selftest
```

**Limits:**
- On Linux hosts, the mounted folder must be writable by uid 1000.
- The image is about 5–6 GB on disk, mostly FreeCAD.
- The FEA is linear-elastic, one solid at a time, with no contact. Gear checks are Lewis screening only. The report says when a physical test or a fuller analysis is still needed.
