---
name: fasteners
description: Add standard screws, bolts, nuts, washers and set screws (ISO, DIN, ASME) to FreeCAD models with the Fasteners workbench - seated in holes, stacked with washers and nuts, sized correctly, and checked. Use whenever a design is bolted or screwed together.
---

# Fasteners (Fasteners workbench 0.6, FreeCAD 26.3)

Generate fasteners with the Fasteners workbench; never model them by hand. They are exact standard parts and carry their designation, for example `Hexagon socket head cap screw ISO 4762 - M6 x 20`. Everything below was tested through `execute_python`.

## Helper
```python
import FreeCAD as App, FreeCADGui as Gui
Gui.activateWorkbench("FastenersWorkbench")  # loads the module
import FastenersCmd
doc = App.ActiveDocument

def circle_edge(obj, radius, z):
    """A hole's circular edge, by radius and height in the part's own coordinates."""
    shape = obj.Shape.copy(); shape.Placement = App.Placement()
    for i, e in enumerate(shape.Edges, 1):
        c = e.Curve
        if c.TypeId == "Part::GeomCircle" and abs(c.Radius - radius) < 1e-6 and abs(c.Center.z - z) < 1e-6:
            return f"Edge{i}"
    raise ValueError(f"no circle r={radius} z={z} on {obj.Label}")

def fastener(kind, attach, diameter, length=None, container=None, **props):
    """kind e.g. "ISO4762"; attach = (part, [edge]) or None; diameter e.g. "M6"; length e.g. "20"."""
    o = doc.addObject("Part::FeaturePython", kind)
    FastenersCmd.FSScrewObject(o, kind, attach)
    FastenersCmd.FSViewProviderTree(o.ViewObject)
    o.Diameter = diameter  # always explicit: "Auto" picked M8 for an M6 clearance hole
    doc.recompute()        # refreshes the allowed lengths for this diameter
    if length:
        o.Length = length  # must be one of o.getEnumerationsOfProperty("Length")
    for k, v in props.items():
        setattr(o, k, v)
    if container is not None:
        container.addObject(o)  # same container (Assembly or App::Part) as the attached part
    doc.recompute()
    return o
```

## Through-bolt: screw, washer, nut
Example: an 8 mm plate with an M6 clearance hole (Ø6.6, so radius 3.3) from z=0 to z=8.
```python
screw  = fastener("ISO4762", (plate, [circle_edge(plate, 3.3, 8)]), "M6", "20")    # head on the top face
washer = fastener("ISO7089", (plate, [circle_edge(plate, 3.3, 0)]), "M6", Invert=True)
nut    = fastener("ISO4032", (plate, [circle_edge(plate, 3.3, 0)]), "M6", Invert=True,
                  Offset=washer.Shape.BoundBox.ZLength)                             # below the washer
```
- **Attach** to the hole's circular edge on the side where the part should sit. The fastener seats on that face and points into the hole.
- **`Invert=True`** flips a part attached to the far side so it sits outside the plate. Without it, the washer and nut end up inside the plate.
- **`Offset`** (in mm) stacks a part along the axis. For example, the nut sits on top of the washer by the washer's thickness.
- If the part is inside an Assembly or App::Part, pass `container=` that same container. Otherwise the fastener lands at the part's local coordinates.

## Sizing
- **Hole first.** Clearance holes and tap drills come from the `mechanical-design-rules` skill (M6: 6.6 clearance, 5.0 tap drill).
- **Through-bolt length** must be at least clamp thickness + washer(s) + nut height + 2 thread pitches. Round up to the next value in `Length`.
  - Example: M6 through 8 mm with washer and nut needs 8 + 1.6 + 5.2 + 2 = 16.8, so use 20.
- **Into a tapped hole:** length = clamp thickness + engagement.
  - Engagement is at least 1×D in steel, 1.5×D in aluminium, 2×D in plastic.
  - Drill the tapped hole at least 2 pitches deeper than the screw reaches.
- Use the **same diameter** for all the parts of one joint.

## Common types
| Need | Type code |
|---|---|
| Socket head cap screw (default choice) | `ISO4762` |
| Hex head bolt, partial thread / full thread | `ISO4014` / `ISO4017` |
| Button head, low profile | `ISO7380-1` |
| Countersunk (flush) | `ISO10642`, with a 90° countersink in the part |
| Set screw: flat / cone / cup point | `ISO4026` / `ISO4027` / `ISO4029` |
| Hex nut / thin nut | `ISO4032` / `ISO4035` |
| Nylon-insert lock nut | `ISO7040` (regular), `DIN985` (thin) |
| Plain washer / chamfered / large | `ISO7089` / `ISO7090` / `ISO7093-1` |

For the full list, read `o.getEnumerationsOfProperty("Type")` on a fastener of the same family (screw, nut or washer).

## Checking
- Run `check_interference`.
  - **Screw–nut and screw–tapped-hole overlaps are expected.** They are thread engagement, because the nut is modelled at the thread's minor diameter. Say so in your report.
  - **Screw–clearance-hole overlap means the hole is too small.** Fix the hole.
  - **Head or nut overlapping a neighbouring part** is a real clash. Move the fastener, or use a low-profile type.
- In your final answer, list the fasteners with quantities. That is the user's purchasing list.
  - Screws carry a full `StdDesignator`.
  - Nuts and washers leave it empty, so write `<Type> <Diameter>` instead, for example `ISO 4032 M6 hex nut`.
