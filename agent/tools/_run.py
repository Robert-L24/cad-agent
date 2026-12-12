"""Helper for tool files that run a program. The leading _ keeps the server from loading it as a tool.

Use it from any tool file, built-in or in /work/tools/:  from tools._run import SKILLS, run_script
"""

import asyncio
import json
import pathlib

from mcp.server.mcpserver.exceptions import ToolError  # its message reaches the agent; other errors don't

SKILLS = "/opt/cad-agent/skills"
PYTHON = "/opt/freecad/bin/python"  # has numpy, scipy, gmsh, scikit-fem, pint, CoolProp; the server's own Python doesn't


async def run_script(script: str, args: list[str], workdir: str) -> dict:
    """Run `python <script> <args>` in workdir. Return its JSON output, or its text if it prints no JSON."""
    pathlib.Path(workdir).mkdir(parents=True, exist_ok=True)
    proc = await asyncio.create_subprocess_exec(
        PYTHON, script, *map(str, args), cwd=workdir,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    out, err = await proc.communicate()
    if proc.returncode:
        raise ToolError(f"{pathlib.Path(script).name} exited with {proc.returncode}:\n{err.decode()[-3000:]}")
    text = out.decode()
    try:  # libraries sometimes print a line before the JSON, or after it
        return json.JSONDecoder().raw_decode(text, text.index("{"))[0]
    except ValueError:
        return {"output": text[-20000:]}
