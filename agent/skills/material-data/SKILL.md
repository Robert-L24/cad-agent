---
name: material-data
description: Where and how to get material properties (strength, modulus, density, fatigue, thermal, price) from reliable sources, and how to record them with citations in the design's calcs/materials.csv. Use whenever a calculation, FEA, material selection or report needs a material property. The image holds no material tables, and remembered values are not allowed.
---

# Material data

No material property tables ship with this agent. Fetch every value from a source and cite it.

## Sources
| Material | Where to look |
|---|---|
| Metals, by exact grade and temper | ASM Aerospace Specification Metals datasheets (https://asm.matweb.com), MatWeb (https://www.matweb.com), AZoM (https://www.azom.com), the stockholder's datasheet (Aalco, thyssenkrupp Materials) |
| European steels (S235, C45, 42CrMo4...) | Key to Steel / SteelNumber (https://www.steelnumber.com), mill datasheets (SSAB https://www.ssab.com, Outokumpu for stainless) |
| Aluminium extrusions and sheet | The producer's datasheet (Hydro https://www.hydro.com, Constellium), ASM datasheets above |
| Engineering plastics | The manufacturer's technical data sheet (Covestro, BASF, DuPont, SABIC), CAMPUS (https://www.campusplastics.com) |
| 3D-printing filaments and resins | The maker's technical data sheet (e.g. Prusament at https://www.prusa3d.com, Formlabs, BASF Forward AM) |
| Fluids and gases | CoolProp, through the `thermal_fluids` tool |
| Rough physical values for non-critical use | Engineering ToolBox (https://www.engineeringtoolbox.com) |
| Prices | The supplier's price page for the stock form you would buy, or a quote |

The governing standard is the best citation when the source quotes it, e.g. EN 10025-2 for structural steel, EN 755-2 for aluminium extrusions, ASTM A36.

Some sites refuse automated access. Then search for the material's datasheet PDF from its producer or a stockholder. If you still can't get a value, ask the user for the datasheet. Meanwhile use a clearly conservative value marked **ASSUMED**.

## Rules
1. **Name the exact material.** Give the grade, the temper or heat treatment, the product form, and the thickness or diameter. For example 6061-T6 extrusion, 6 mm, not just "aluminium". Strength depends on all of these.
2. **Strength checks use minimum values:** the specification minimum, or A- or S-basis values. If the source only gives typical values, say so in the report and carry extra margin.
3. **Check the conditions:** service temperature, and the size range the values apply to. For printed parts, check the build direction and use the weakest one (usually Z), the infill, and whether the part is annealed.
4. **Fatigue:** use the source's fatigue strength at a stated number of cycles. Without one, estimate per Shigley (Se' = 0.5·Sut for steels with Sut up to 1400 MPa) and label it as an estimate. Aluminium and most plastics have no endurance limit, so use the strength at the design life in cycles.
5. **Record every value** in `/work/designs/<name>/calcs/materials.csv`:
   - copy the columns of `materials_template.csv` in this skill folder;
   - leave a cell empty if the value wasn't looked up;
   - in `source`, put the URL (or document and page) and the date you read it.

   Calculations, FEA runs and the report take their values from this file, so each number has exactly one source. The `rank_materials` tool reads the same file (`--db calcs/materials.csv`).
6. **Don't reuse values between designs** without checking the source again, unless the earlier design's file cites it.
