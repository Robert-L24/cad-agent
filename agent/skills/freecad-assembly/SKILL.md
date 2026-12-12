---
name: freecad-assembly
description: How to build mechanical assemblies in FreeCAD 26.3 from Python - Assembly container, grounding, joints (Fixed, Revolute, Slider, Cylindrical...), finding faces and edges by geometry, offsets, solving, multiple instances via links, checking the result, and ISO 286 fits, bearing seats and clearances between mating parts. Use whenever the design has more than one part.
---

# Assemblies in FreeCAD 26.3

Everything below was tested on FreeCAD 26.3 (and 1.1.3) through `execute_python`. Run the snippets inside FreeCAD and return values with `_result_`.

## 1. Container and joint group (once per assembly)
```python
import FreeCAD as App, FreeCADGui as Gui
Gui.activateWorkbench("AssemblyWorkbench")  # loads the joint module
import JointObject
doc = App.ActiveDocument
asm = doc.addObject("Assembly::AssemblyObject", "Assembly")
joints = asm.newObject("Assembly::JointGroup", "Joints")
```
In later calls, fetch the objects again with `doc.getObject("Assembly")` and `doc.getObject("Joints")`.

## 2. Parts
Model each part as its own PartDesign Body. Put it into the assembly by either route:
- create it inside the assembly: `asm.newObject("PartDesign::Body", "Plate")`;
- build it at the document root, for example with `create_partdesign_body` and the sketch tools, then move it in with `asm.addObject(body)`.

For **repeated parts** (bolts, rollers), create links instead of copies:
```python
link = asm.newObject("App::Link", "Bolt_2"); link.LinkedObject = doc.getObject("Bolt")
```
A link can take its own joints, just like a body.

## 3. Ground exactly one part
```python
JointObject.GroundedJoint(joints.newObject("App::FeaturePython", "GroundedBase"), base)
```

## 4. Find faces and edges by geometry, never by guessing names
Element names such as `Face3` change when a model changes. Look them up from geometry each time, in the part's own coordinates:
```python
def planar_face(obj, normal, offset):
    """Planar face whose outward normal is `normal`, lying at `offset` along it."""
    shape = obj.Shape.copy(); shape.Placement = App.Placement()
    n = App.Vector(*normal)
    for i, f in enumerate(shape.Faces, 1):
        if f.Surface.TypeId == "Part::GeomPlane" and f.normalAt(0, 0).isEqual(n, 1e-6) \
                and abs(f.CenterOfMass.dot(n) - offset) < 1e-6:
            return f"Face{i}"
    raise ValueError(f"no face normal={normal} offset={offset} on {obj.Label}")

def circle_edge(obj, radius, z):
    """Circular edge with this radius whose centre is at height z."""
    shape = obj.Shape.copy(); shape.Placement = App.Placement()
    for i, e in enumerate(shape.Edges, 1):
        c = e.Curve
        if c.TypeId == "Part::GeomCircle" and abs(c.Radius - radius) < 1e-6 and abs(c.Center.z - z) < 1e-6:
            return f"Edge{i}"
    raise ValueError(f"no circle r={radius} z={z} on {obj.Label}")
```
If an axis isn't along Z, adapt the helper (for example, compare `c.Axis` and `c.Center`). Don't hard-code element names.

## 5. Joints
```python
def joint(name, kind, part1, elem1, part2, elem2):
    j = joints.newObject("App::FeaturePython", name)
    JointObject.Joint(j, JointObject.JointTypes.index(kind))
    j.Proxy.setJointConnectors(j, [[part1, [elem1, elem1]], [part2, [elem2, elem2]]])  # also solves
    return j
```
Each reference is `[part, [element, vertex]]`. Passing the same element twice is fine.
- **Face:** the connector sits at the face centre, with Z along the face normal.
- **Circular edge:** the connector sits at the circle centre, on the circle's axis.

The available types are `Fixed, Revolute, Cylindrical, Slider, Ball, Distance, Parallel, Perpendicular, Angle, RackPinion, Screw, Gears, Belt`.

| Mechanical intent | Joint and references |
|---|---|
| Bolted or welded block on a plate | `Fixed`: plate top face and block bottom face. Face-to-face mating is handled for you. |
| Shaft in a bearing or hole (rotates) | `Revolute`: the hole's circular edge and the shaft's circular edge. |
| Shaft that slides and rotates | `Cylindrical`, same references. |
| Carriage on a rail | `Slider`: references whose Z axes run along the rail. |
| Ball or spherical joint | `Ball`. |

**Offsets.** `j.Offset1` and `j.Offset2` (each an `App.Placement`) move the connector point on part 1 or part 2, in that connector's frame.
- Example: a shaft whose connector is its bottom circle gets `Offset2 = App.Placement(App.Vector(0, 0, 20), App.Rotation())`. The connector moves 20 mm up the shaft, so the shaft hangs 20 mm deeper, through the hole.
- After changing offsets, call `asm.solve()` (it returns 0 on success), then `doc.recompute()`.

## 6. Verify every time
```python
_result_ = {"solve": asm.solve(), "grounded": asm.isPartGrounded(base),
            "connected": {p.Label: asm.isPartConnected(p) for p in parts},
            "bbox": {p.Label: str(p.Shape.BoundBox) for p in parts}}
```
- Read the bounding boxes. Do they match the intended layout?
- Then run the `check_interference` tool and take a `get_screenshot`.
- A part that is not connected is still free: add the missing joint.

## Fits and clearances between mating parts
Model nominal sizes, and record the fit in the label or in `Params`, for example `Bore Ø22 H7`. Don't model the tolerances themselves; check critical gaps with the `tolerance-stackup` skill.

| Fit (ISO 286, hole basis) | Use | At Ø10: hole / shaft (mm) |
|---|---|---|
| H7/h6 | Sliding or locating; assembles by hand | +0/+0.015 / 0/−0.009 |
| H7/g6 | Precise running fit | shaft −0.005/−0.014 |
| H8/f7 | Loose running fit | +0/+0.022 / −0.013/−0.028 |
| H7/k6 | Transition; light press | shaft +0.010/+0.001 |
| H7/p6 | Press fit; permanent | shaft +0.024/+0.015 |

- **Ball-bearing seats with a rotating shaft:** use k6 on the shaft and H7 in the housing. Add shoulders for axial location, with the shoulder diameter from the bearing catalogue.
- Common deep-groove bearings (d × D × B, mm):

  | Bearing | 608 | 6000 | 6001 | 6200 | 6201 | 6202 | 6204 |
  |---|---|---|---|---|---|---|---|
  | Size | 8×22×7 | 10×26×8 | 12×28×8 | 10×30×9 | 12×32×10 | 15×35×11 | 20×47×14 |

  Size the bearing for life with the `machine-element-sizing` skill.
- **3D-printed fits:** ISO fits don't apply. Use 0.2 mm clearance per side for sliding, 0.1 mm for snug, and 0 to −0.1 mm for press. Test-print a coupon first.
- **Running clearance** between parts that move: at least 0.5 mm machined and 1 mm printed. Check it at both extremes of the motion.

## Live mode (no `execute_python`)
Joints need Python, so in live mode assemble by placement instead:
1. Keep the parts at the document root.
2. Position each part with `set_placement(object_name, position=[x, y, z], rotation=[yaw, pitch, roll])`, using positions computed from part dimensions.
3. Verify with `check_interference` and a screenshot.

Tell the user that joints can be added later in sandboxed mode.
