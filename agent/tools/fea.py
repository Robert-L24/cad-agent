"""FEA tool: linear static and modal analysis of a part. How to use it well: the quick-fea skill."""

from freecad_mcp.server import mcp
from tools._run import SKILLS, run_script


@mcp.tool()
async def run_fea(args: list[str], workdir: str) -> dict:
    """Linear-elastic static or modal FEA of one solid in a STEP file (gmsh tets + scikit-fem). Units mm, N, MPa, t/mm3.

    args are the command-line arguments of fea.py. Paths in them, and the results (<out>.json, <out>_vm.png),
    are relative to workdir, the design folder.
    Static: ["fea/bracket.step", "--E", "69000", "--nu", "0.33", "--fix", "x[0] < 1e-3",
             "--load", "x[0] > 149.999", "--force", "0,0,-500", "--size", "4", "--out", "fea/run1"]
    Modal:  ["fea/bracket.step", "--E", "69000", "--rho", "2.7e-9", "--fix", "x[0] < 1e-3", "--modes", "6", "--out", "fea/modal"]
    --fix and --load are numpy expressions on facet midpoints x. Follow the quick-fea skill: hand calculation
    first, then a mesh-convergence run.
    """
    return await run_script(f"{SKILLS}/quick-fea/scripts/fea.py", args, workdir)
