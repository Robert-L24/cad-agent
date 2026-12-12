"""Thermal-fluids tool. How to use it well: the thermal-fluids-calc skill."""

from freecad_mcp.server import mcp
from tools._run import SKILLS, run_script


@mcp.tool()
async def thermal_fluids(args: list[str], workdir: str) -> dict:
    """Fluid properties (CoolProp), pipe pressure drop and pump head, heat exchangers (LMTD / e-NTU), fins. SI units.

    args, for example: ["props", "--fluid", "Water", "--T", "40"],
    ["pipe", "--D", "0.0525", "--L", "50", "--Q", "0.004", "--K", "3.2", "--T", "20"],
    ["hx", "--mh", "0.5", "--cph", "4180", "--mc", "0.8", "--cpc", "4180", "--Thi", "80", "--Tci", "15", "--UA", "2500"],
    ["fin", "--k", "200", "--h", "40", "--L", "0.03", "--t", "0.002", "--w", "0.05", "--Tb", "85", "--Tinf", "25"].
    ["<command>", "--help"] lists the options.
    """
    return await run_script(f"{SKILLS}/thermal-fluids-calc/scripts/thermo_fluids.py", args, workdir)
