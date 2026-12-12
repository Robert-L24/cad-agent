"""End-to-end check: server starts, tools load, bridge answers, interference is found,
and every engineering skill script runs (FEA checked against a hand calculation).

Run inside the container: docker run --rm cad-agent selftest
"""

import asyncio
import json
import os
import subprocess
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SETUP = """
import FreeCAD, Part
doc = FreeCAD.newDocument("Smoke")
a = doc.addObject("Part::Box", "A"); a.Length = a.Width = a.Height = 10
b = doc.addObject("Part::Box", "B"); b.Length = b.Width = b.Height = 10
b.Placement.Base = FreeCAD.Vector(5, 5, 5)  # overlaps A by 5x5x5 = 125 mm3
part = doc.addObject("App::Part", "Far")
part.Placement.Base = FreeCAD.Vector(100, 0, 0)
c = doc.addObject("Part::Box", "C"); part.addObject(c)  # global x=100, touches nothing
d = doc.addObject("Part::Box", "D"); part.addObject(d)
d.Length = d.Width = d.Height = 2
d.Placement.Base = FreeCAD.Vector(-100, 0, 0)  # global origin: 8 mm3, all inside A
body = doc.addObject("PartDesign::Body", "E")  # checked once, as the body
body.newObject("PartDesign::AdditiveBox", "EBox")
body.Placement.Base = FreeCAD.Vector(0, 0, 50)
cut = doc.addObject("Part::Cut", "Cut")  # its inputs F, G are consumed
cut.Base = doc.addObject("Part::Box", "F"); cut.Tool = doc.addObject("Part::Box", "G")
cut.Tool.Length = cut.Tool.Width = cut.Tool.Height = 5
cut.Placement.Base = FreeCAD.Vector(0, 50, 0)
k = doc.addObject("Part::Box", "K")  # references A (attached to its face): A must still be checked
k.AttachmentSupport = [(a, "Face6")]; k.MapMode = "FlatFace"
k.AttachmentOffset = FreeCAD.Placement(FreeCAD.Vector(500, 0, 0), FreeCAD.Rotation())
import FreeCADGui; FreeCADGui.activateWorkbench("AssemblyWorkbench"); import JointObject
asm = doc.addObject("Assembly::AssemblyObject", "Asm")  # joints must not count as parts
asm.Placement.Base = FreeCAD.Vector(0, 0, 200)
h = asm.newObject("Part::Box", "H")
JointObject.GroundedJoint(asm.newObject("Assembly::JointGroup", "Joints").newObject("App::FeaturePython", "Ground"), h)
link = asm.newObject("App::Link", "HLink"); link.LinkedObject = h  # same spot as H: 1000 mm3
doc.recompute()
Part.makeBox(100, 10, 10).exportStep("/tmp/selftest/beam.step")  # cantilever for the FEA check
"""

S = "/opt/cad-agent/skills"
SCRIPTS = [  # one run of every skill script, the way the agent calls them
    [f"{S}/machine-element-sizing/scripts/me_sizing.py", "bolt", "--size", "M10", "--load", "24000", "--n-bolts", "4", "--fatigue"],
    [f"{S}/engineering-calc-report/scripts/calc_template.py"],
    [f"{S}/material-selection/scripts/rank_materials.py", "--index", "stiff-beam", "--top", "3", "--out", "sel"],
    [f"{S}/tolerance-stackup/scripts/stackup.py", f"{S}/tolerance-stackup/scripts/example_chain.csv", "--lsl", "0.1", "--usl", "0.6", "--out", "stack"],
    [f"{S}/design-review-package/scripts/review_tables.py", "bom", f"{S}/design-review-package/scripts/example_bom.csv", "--qty", "500", "--out", "bom"],
    [f"{S}/thermal-fluids-calc/scripts/thermo_fluids.py", "props", "--fluid", "Water", "--T", "40"],
    [f"{S}/mechanics-visuals/scripts/mech_plots.py", "mohr", "--sx", "80", "--sy", "-40", "--txy", "30", "--out", "mohr"],
    ["-c", "import ezdxf"],
    # Steel cantilever 100x10x10, 100 N at the tip: hand calculation FL^3/3EI = 0.2 mm.
    [f"{S}/quick-fea/scripts/fea.py", "beam.step", "--E", "200000", "--fix", "x[0] < 1e-3",
     "--load", "x[0] > 99.999", "--force", "0,0,-100", "--size", "3", "--out", "beam"],
]


def run_scripts():
    for args in SCRIPTS:
        r = subprocess.run(["python", *args], cwd="/tmp/selftest", capture_output=True, text=True)
        assert r.returncode == 0, f"{args[0]} failed:\n{r.stderr[-1500:]}"
    fea = json.load(open("/tmp/selftest/beam.json"))["static"]
    assert abs(fea["max_disp_mm"] / 0.2 - 1) < 0.05 and fea["equilibrium_error_pct"] < 1, fea
    return fea["max_disp_mm"]


def payload(result):
    assert not result.is_error, result.content
    return json.loads(result.content[0].text)


async def main():
    os.makedirs("/tmp/selftest", exist_ok=True)
    # Pass the full environment like the agents do (the client default strips FREECAD_*).
    server = StdioServerParameters(
        command=sys.executable, args=["/opt/cad-agent/server.py"], env=dict(os.environ)
    )
    async with stdio_client(server) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        names = {t.name for t in (await session.list_tools()).tools}
        missing = {"check_interference", "execute_python"} - names
        assert not missing, f"tools missing: {missing}"
        assert payload(await session.call_tool("execute_python", {"code": SETUP}))["success"]
        found = payload(await session.call_tool("check_interference", {"document": "Smoke"}))
        await session.call_tool("execute_python", {"code": "FreeCAD.closeDocument('Smoke')"})
    pairs = {(h["a"], h["b"]): h["volume_mm3"] for h in found["interferences"]}
    assert pairs == {("A", "B"): 125.0, ("A", "D"): 8.0, ("H", "HLink"): 1000.0}, found
    assert sorted(found["solids_checked"]) == ["A", "B", "C", "Cut", "D", "E", "H", "HLink", "K"], found
    disp = run_scripts()
    print(f"selftest OK: {len(names)} tools, interference found {pairs}, "
          f"{len(SCRIPTS)} skill scripts ran, cantilever FEA {disp:.4f} mm vs 0.2 mm by hand")


asyncio.run(main())
