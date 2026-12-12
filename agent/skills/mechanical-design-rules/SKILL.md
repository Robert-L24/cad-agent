---
name: mechanical-design-rules
description: Engineering rules of thumb for mechanical parts and assemblies - bolt clearance and tapped hole sizes, shaft/hole fits (ISO 286), bearing seats, wall thickness and corner radii for CNC and 3D printing, and a design review checklist. Use when sizing holes, fits, clearances or walls, or before delivering a design.
---

# Mechanical design rules

These are defaults. Follow the user's numbers when they give them, and list the defaults you used in your final answer.

## Metric bolts (ISO 273 clearance, ISO 261 coarse thread)
| Size | Clearance hole, normal (medium) | Close (fine) | Tap drill | Counterbore Ø × depth (ISO 4762 cap screw) | Head Ø (ISO 4762) |
|---|---|---|---|---|---|
| M2 | 2.4 | 2.2 | 1.6 | 4.4 × 2.2 | 3.8 |
| M2.5 | 2.9 | 2.7 | 2.05 | 5.5 × 2.7 | 4.5 |
| M3 | 3.4 | 3.2 | 2.5 | 6.5 × 3.3 | 5.5 |
| M4 | 4.5 | 4.3 | 3.3 | 8 × 4.4 | 7 |
| M5 | 5.5 | 5.3 | 4.2 | 10 × 5.4 | 8.5 |
| M6 | 6.6 | 6.4 | 5.0 | 11 × 6.5 | 10 |
| M8 | 9.0 | 8.4 | 6.8 | 15 × 8.6 | 13 |
| M10 | 11.0 | 10.5 | 8.5 | 18 × 10.8 | 16 |
| M12 | 13.5 | 13.0 | 10.2 | 20 × 13 | 18 |

- Thread engagement: at least 1×D in steel, 1.5×D in aluminium, 2×D in plastic. In 3D-printed parts, use heat-set inserts (hole about 0.9 × insert outer diameter) instead of tapping.
- Keep at least 1.5×D of material from the hole centre to an edge.
- Leave wrench and key access: about 2×D of free space around the head, axially.

## Fits (ISO 286, hole-basis)
| Fit | Use | Example at Ø10 (hole / shaft, mm) |
|---|---|---|
| H7/h6 | Sliding or locating, assembles by hand | hole +0/+0.015, shaft 0/−0.009 |
| H7/g6 | Running fit, rotates freely, precise | shaft −0.005/−0.014 |
| H8/f7 | Loose running fit | hole +0/+0.022, shaft −0.013/−0.028 |
| H7/k6 | Transition, light press | shaft +0.010/+0.001 |
| H7/p6 | Press fit, permanent | shaft +0.024/+0.015 |

- Model nominal sizes, and write the fit in the part's label or the spreadsheet, for example `Bore Ø22 H7`. Don't model the tolerances.
- **Ball-bearing seats:** with a rotating shaft, use k6 on the shaft and H7 in the housing. Add a shoulder for axial location; shoulder diameter roughly half-way up the inner or outer ring, per the bearing catalogue. Common deep-groove bearings (d × D × B): 608 is 8×22×7, 6000 is 10×26×8, 6001 is 12×28×8, 6200 is 10×30×9, 6201 is 12×32×10, 6202 is 15×35×11, 6204 is 20×47×14.
- **3D-printed fits:** forget ISO. Give 0.2 mm clearance per side for sliding, 0.1 mm for snug, and 0 to −0.1 mm for press, then test-print a coupon.

## Manufacturing limits
| Process | Min wall | Inside corner radius | Other |
|---|---|---|---|
| CNC milling (aluminium) | 1 mm, 2 mm preferred | ≥ ⅓ of pocket depth, at least the tool radius (e.g. R3 for Ø6 cutter) | Pocket depth ≤ 4 × tool Ø; avoid sharp inside vertical corners |
| CNC turning | 1 mm | Tool nose radius R0.4 | Add an undercut or relief at shoulders that mate |
| FDM 3D printing | 1.2 mm (3 perimeters of 0.4) | Any | Overhangs ≤ 45°; holes print about 0.2 mm undersize; orient so loads act across layers, not peeling them |
| SLA/SLS printing | 0.8 mm | Any | Add drain holes to hollow parts |
| Sheet metal | Material thickness t | Inside bend radius ≥ t | Keep holes ≥ 2t from bends |

- Break every sharp outside edge on machined parts: chamfer 0.5 mm × 45°, or fillet R0.5 on printed parts.
- Material defaults when the user hasn't specified:
  - aluminium 6061-T6: 2.70 g/cm³, yield 276 MPa;
  - steel S235: 7.85 g/cm³, yield 235 MPa;
  - PLA: 1.24 g/cm³;
  - PETG: 1.27 g/cm³.

## Review checklist (before delivering)
- [ ] `check_interference` is clean, except for intended press fits, which you name.
- [ ] Moving parts have running clearance: ≥ 0.5 mm machined, ≥ 1 mm printed. Check the extreme positions of the motion.
- [ ] Every fastener has a clearance hole on one side and thread or a nut on the other, edge distance ≥ 1.5×D, and tool access.
- [ ] Walls and corner radii meet the process limits above.
- [ ] The part can be made in the chosen process. Name the setups or print orientation.
- [ ] Mass is plausible: Shape.Volume × density.
- [ ] Driving dimensions are in `Params`, and every part has a clear label.
