"""Machine element sizing tool (Shigley). How to use it well: the machine-element-sizing skill."""

from freecad_mcp.server import mcp
from tools._run import SKILLS, run_script


@mcp.tool()
async def size_machine_element(args: list[str], workdir: str) -> dict:
    """Size or check a bolted joint, shaft (fatigue), rolling bearing (L10), helical spring, fillet weld or spur gear.

    SI units: N, mm, MPa, N*mm, rpm. args are a subcommand and its options, for example
    ["bolt", "--size", "M10", "--grade", "8.8", "--load", "24000", "--n-bolts", "4", "--fatigue"],
    ["shaft", "--Ma", "70000", "--Tm", "120000", "--Kf", "1.7", "--Kfs", "1.5", "--Sut", "690", "--Sy", "580"],
    ["bearing", "--type", "ball", "--Fr", "2500", "--rpm", "1800", "--hours", "20000", "--reliability", "0.95"].
    Subcommands: bolt, shaft, bearing, spring, weld, gear; ["<subcommand>", "--help"] lists the options.
    Returns the inputs, intermediate values and PASS/FAIL checks. Save the result in the design's calcs/ folder.
    """
    return await run_script(f"{SKILLS}/machine-element-sizing/scripts/me_sizing.py", args, workdir)
