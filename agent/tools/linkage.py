"""Linkage synthesis and checking tools. How to use them well: the linkage-synthesis skill."""

from freecad_mcp.server import mcp
from tools._run import SKILLS, run_script


@mcp.tool()
async def synthesize_linkage(args: list[str], workdir: str) -> dict:
    """Find a planar four-bar or six-bar linkage whose end-effector traces a target path.

    args: ["target.csv", "--out", "mech.json", "--max-nodes", "8"] (CSV with an x,y header), or
    ["--preset", "ellipse", "--out", "mech.json"]. Add "--invariant" if a rotated or mirrored path is fine,
    "--seed", "1" to try another solution. Takes from seconds to a few minutes. Paths relative to workdir.
    """
    return await run_script(f"{SKILLS}/linkage-synthesis/scripts/synth.py", args, workdir)


@mcp.tool()
async def check_linkage(args: list[str], workdir: str) -> dict:
    """Validate, simulate, compare or plot a linkage from synthesize_linkage.

    args: ["validate", "mech.json"], ["plot", "mech.json", "--target", "mech_target.csv", "--out", "mech.png"],
    ["simulate", "mech.json", "--out", "path.csv"], or ["compare", "target.csv", "curve.csv"]. Paths relative to workdir.
    """
    return await run_script(f"{SKILLS}/linkage-synthesis/scripts/linkage.py", args, workdir)
