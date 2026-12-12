"""Material selection tool (Ashby). How to use it well: the material-selection skill."""

from freecad_mcp.server import mcp
from tools._run import SKILLS, run_script


@mcp.tool()
async def rank_materials(args: list[str], workdir: str) -> dict:
    """Screen and rank materials by an Ashby performance index, with hard limits.

    No material database is built in: --db is the design's calcs/materials.csv, with properties fetched from
    cited sources (material-data skill). args, for example:
    ["--db", "calcs/materials.csv", "--index", "stiff-beam", "--Tmin", "80", "--exclude", "ceramic", "--top", "8", "--out", "calcs/sel"].
    Add "--minimize-cost" to rank per unit cost; also --sy-min, --E-min, --KIC-min. ["--help"] lists the indices.
    Writes <out>.json and <out>_chart.png, relative to workdir.
    """
    return await run_script(f"{SKILLS}/material-selection/scripts/rank_materials.py", args, workdir)
