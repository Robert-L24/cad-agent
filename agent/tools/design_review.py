"""Design review tables: DFMEA ranking and BOM cost roll-up. How to use them well: the design-review-package skill."""

from freecad_mcp.server import mcp
from tools._run import SKILLS, run_script


@mcp.tool()
async def review_tables(args: list[str], workdir: str) -> dict:
    """Rank a DFMEA by RPN and action priority, or roll up a costed multi-level BOM (Pareto, longest lead time).

    args: ["fmea", "fmea.csv", "--rpn-threshold", "100", "--out", "fmea_ranked"] or
          ["bom", "bom.csv", "--qty", "500", "--out", "bom_rollup"], paths relative to workdir.
    CSV examples: /opt/cad-agent/skills/design-review-package/scripts/example_fmea.csv and example_bom.csv.
    Writes <out>.csv and <out>.md.
    """
    return await run_script(f"{SKILLS}/design-review-package/scripts/review_tables.py", args, workdir)
