"""Tolerance stack-up tool. How to use it well: the tolerance-stackup skill."""

from freecad_mcp.server import mcp
from tools._run import SKILLS, run_script


@mcp.tool()
async def tolerance_stackup(args: list[str], workdir: str) -> dict:
    """1-D tolerance stack-up: worst case, RSS and Monte Carlo, contributor ranking and reject rate.

    args: ["chain.csv", "--lsl", "0.10", "--usl", "0.60", "--out", "calcs/stack"], paths relative to workdir.
    The chain CSV format is in the tolerance-stackup skill; an example is
    /opt/cad-agent/skills/tolerance-stackup/scripts/example_chain.csv. Writes <out>.json, <out>_contrib.png, <out>_hist.png.
    """
    return await run_script(f"{SKILLS}/tolerance-stackup/scripts/stackup.py", args, workdir)
