"""Mechanics figures for reports. How to use them well: the mechanics-visuals skill."""

from freecad_mcp.server import mcp
from tools._run import SKILLS, run_script


@mcp.tool()
async def mechanics_plot(args: list[str], workdir: str) -> dict:
    """Draw a report figure and return its key numbers: Mohr's circle, beam shear/moment/deflection, S-N or stress-strain curve.

    args, for example: ["mohr", "--sx", "80", "--sy", "-40", "--txy", "30", "--out", "mohr"],
    ["beam", "--L", "2000", "--support", "simply", "--point", "800:5000", "--udl", "0:2000:2", "--I", "8.3e6", "--out", "beam"],
    ["sn", "--Sut", "690", "--Se", "280", "--out", "sn"]. ["<command>", "--help"] lists the options.
    Writes <out>.png and <out>.svg, relative to workdir.
    """
    return await run_script(f"{SKILLS}/mechanics-visuals/scripts/mech_plots.py", args, workdir)
