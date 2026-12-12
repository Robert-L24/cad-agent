"""End-to-end check: server starts, tools load, bridge answers, interference is found,
and every calculation tool runs (FEA checked against a hand calculation).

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
W = "/tmp/selftest"
TOOL_RUNS = [  # one call of every calculation tool, the way the agent makes it
    ("size_machine_element", ["bolt", "--size", "M10", "--load", "24000", "--n-bolts", "4", "--fatigue"]),
    ("rank_materials", ["--db", "test_materials.csv", "--index", "stiff-beam", "--top", "3", "--out", "sel"]),
    ("tolerance_stackup", [f"{S}/tolerance-stackup/scripts/example_chain.csv", "--lsl", "0.1", "--usl", "0.6", "--out", "stack"]),
    ("review_tables", ["bom", f"{S}/design-review-package/scripts/example_bom.csv", "--qty", "500", "--out", "bom"]),
    ("thermal_fluids", ["props", "--fluid", "Water", "--T", "40"]),
    ("mechanics_plot", ["mohr", "--sx", "80", "--sy", "-40", "--txy", "30", "--out", "mohr"]),
    ("check_linkage", ["validate", f"{S}/linkage-synthesis/examples/fourbar.json"]),
    # Steel cantilever 100x10x10, 100 N at the tip: hand calculation FL^3/3EI = 0.2 mm.
    ("run_fea", ["beam.step", "--E", "200000", "--fix", "x[0] < 1e-3", "--load", "x[0] > 99.999",
                 "--force", "0,0,-100", "--size", "3", "--out", "beam"]),
]
# Made-up materials: the tool must rank by E^1/2/rho and skip the one with a blank modulus.
TEST_MATERIALS = """name,family,E_GPa,rho_kg_m3,sy_MPa,source
TestStiff,metal,100,1000,100,selftest
TestSoft,polymer,1,1000,10,selftest
TestBlank,metal,,1000,100,selftest
"""
SHELL_RUNS = [[f"{S}/engineering-calc-report/scripts/calc_template.py"], ["-c", "import ezdxf"]]  # used from the shell


def payload(result):
    assert not result.is_error, result.content
    return json.loads(result.content[0].text)


async def main():
    os.makedirs(W, exist_ok=True)
    # Pass the full environment like the agents do (the client default strips FREECAD_*).
    server = StdioServerParameters(
        command=sys.executable, args=["/opt/cad-agent/server.py"], env=dict(os.environ)
    )
    async with stdio_client(server) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        names = {t.name for t in (await session.list_tools()).tools}
        missing = {"check_interference", "execute_python", "synthesize_linkage", "find_parts", *(n for n, _ in TOOL_RUNS)} - names
        assert not missing, f"tools missing: {missing}"
        assert payload(await session.call_tool("execute_python", {"code": SETUP}))["success"]
        found = payload(await session.call_tool("check_interference", {"document": "Smoke"}))
        await session.call_tool("execute_python", {"code": "FreeCAD.closeDocument('Smoke')"})
        parts = payload(await session.call_tool("find_parts", {"query": "beam", "folder": W}))
        with open(f"{W}/test_materials.csv", "w") as f:
            f.write(TEST_MATERIALS)
        for name, args in TOOL_RUNS:
            out = await session.call_tool(name, {"args": args, "workdir": W})
            assert not out.is_error, (name, out.content)
            if name == "run_fea":
                fea = json.loads(out.content[0].text)["static"]
            if name == "rank_materials":
                ranked = json.loads(out.content[0].text)
    pairs = {(h["a"], h["b"]): h["volume_mm3"] for h in found["interferences"]}
    assert pairs == {("A", "B"): 125.0, ("A", "D"): 8.0, ("H", "HLink"): 1000.0}, found
    assert sorted(found["solids_checked"]) == ["A", "B", "C", "Cut", "D", "E", "H", "HLink", "K"], found
    beam = [p for p in parts["parts"] if p["path"] == "beam.step"]
    assert beam and beam[0]["bbox_mm"] == [100.0, 10.0, 10.0], parts
    assert [m["name"] for m in ranked["ranked"]] == ["TestStiff", "TestSoft"], ranked
    assert ranked["rejected"][0]["name"] == "TestBlank", ranked
    assert abs(fea["max_disp_mm"] / 0.2 - 1) < 0.05 and fea["equilibrium_error_pct"] < 1, fea
    for args in SHELL_RUNS:
        r = subprocess.run(["python", *args], cwd=W, capture_output=True, text=True)
        assert r.returncode == 0, f"{args} failed:\n{r.stderr[-1500:]}"
    print(f"selftest OK: {len(names)} tools, interference found {pairs}, {len(TOOL_RUNS) + 1} engineering tools ran, "
          f"cantilever FEA {fea['max_disp_mm']:.4f} mm vs 0.2 mm by hand")


asyncio.run(main())
