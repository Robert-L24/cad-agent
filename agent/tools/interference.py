"""Example tool. To add your own, copy this file into /work/tools/ and edit it.

A tool is an async function decorated with @mcp.tool(). The agent reads its name,
arguments and docstring, so describe what it does and what it returns. To act on
FreeCAD, send Python to the bridge and put the answer in `_result_`.
"""

from freecad_mcp.server import get_bridge, mcp
from mcp.server.mcpserver.exceptions import ToolError  # its message reaches the agent; other errors don't

_CODE = r"""
import FreeCAD, Part

doc = FreeCAD.getDocument(document) if document else FreeCAD.ActiveDocument
if doc is None:
    raise ValueError("No document open")
GROUPS = ("App::Part", "Assembly::AssemblyObject", "App::DocumentObjectGroup")

def is_leaf(o):
    # Visibility is FreeCAD's own record of what is "final": the GUI hides the inputs of
    # booleans, mirrors and so on. (References alone don't mean consumed: fasteners and
    # attachments point at parts that stay.)
    if not (o.isDerivedFrom("App::GeoFeature") or o.isDerivedFrom("App::Link")):
        return False  # joints, spreadsheets...
    if not getattr(o, "Visibility", False) or o.TypeId in GROUPS:
        return False
    parent = o.getParentGeoFeatureGroup()
    return parent is None or parent.TypeId != "PartDesign::Body"  # body features: check the body

solids = []
for o in doc.Objects:
    if not is_leaf(o):
        continue
    shape = Part.getShape(o)  # placed in its parent's coordinates
    if not shape.Solids:
        continue
    parent = o.getParentGeoFeatureGroup()
    if parent is not None:
        shape = shape.copy()
        shape.Placement = parent.getGlobalPlacement().multiply(shape.Placement)
    solids.append((o.Label, shape))

hits = []
for i, (a, sa) in enumerate(solids):
    for b, sb in solids[i + 1:]:
        if not sa.BoundBox.intersect(sb.BoundBox):
            continue
        v = sa.common(sb).Volume
        if v > min_volume:
            hits.append({"a": a, "b": b, "volume_mm3": round(v, 4)})
_result_ = {"document": doc.Name, "solids_checked": [n for n, _ in solids], "interferences": hits}
"""


@mcp.tool()
async def check_interference(document: str = "", min_volume_mm3: float = 0.001) -> dict:
    """Find parts that overlap (collide) in a FreeCAD document.

    Checks every pair of visible, final solids (bodies, primitives, boolean results,
    linked parts) in their global position. Parts that only touch are not reported.
    Run this before calling an assembly finished.

    Args:
        document: Document name. Empty means the active document.
        min_volume_mm3: Overlaps smaller than this are ignored.

    Returns:
        {"document", "solids_checked": [labels], "interferences": [{"a", "b", "volume_mm3"}]}
    """
    code = f"document = {document!r}\nmin_volume = {float(min_volume_mm3)!r}\n" + _CODE
    result = await (await get_bridge()).execute_python(code)
    if not result.success:
        raise ToolError(result.error_traceback or result.stderr)
    return result.result
