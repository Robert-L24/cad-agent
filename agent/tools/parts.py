"""Parts search tool: what can be reused from the user's folder. How to use it well: the parts-catalog skill."""

import pathlib

from freecad_mcp.server import mcp
from tools._run import run_script

SCAN = str(pathlib.Path(__file__).parent / "parts" / "scan.py")


@mcp.tool()
async def find_parts(query: str = "", folder: str = "/work") -> dict:
    """Find parts and earlier designs to reuse: STEP, IGES, STL and FreeCAD files anywhere in the folder.

    For each file it returns:
    - its entry in parts/catalog.md, if it has one (what it is, part number, source, ratings, interfaces);
    - the part names stored inside the file;
    - for STEP, IGES and STL, its measured size: bounding box, volume, and the diameters of its cylindrical faces (bores, shafts, holes).
    Measurements are cached, so repeated searches are fast.
    query: words that must all appear in the path, catalogue entry or stored names (case-insensitive), e.g. "bearing 20".
    Leave it empty to list everything. Catalogued files come first. A file with "catalogued": false has no entry yet:
    identify it and add one, following the parts-catalog skill.
    """
    return await run_script(SCAN, [folder, query], folder)
