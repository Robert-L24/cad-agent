---
name: material-selection
description: Selects engineering materials with the Ashby method — translate function, constraints, objectives into a performance index, screen, rank, and justify a shortlist with charts. Use when the user asks which material to use, compares materials, wants a lighter/cheaper/stiffer alternative, or mentions Ashby charts or performance indices.
---

# Material Selection (Ashby method)

**Tool:** run the commands below with the `rank_materials` tool. Pass everything after the script name as `args`, and the design folder as `workdir`.

## Workflow
1. **Translate the design** into four items and write them down:
   - Function (tie, beam, panel, spring, hinge, heat spreader…)
   - Constraints, both hard (service temp, min strength, corrosion, food-safe) and geometric (fixed length, fixed width)
   - Objective (minimize mass, cost, or volume)
   - Free variable (usually section size or thickness)
2. **Pick the performance index.** Use the table in `references/indices.md`. If the case isn't listed, derive it: write the objective, eliminate the free variable using the constraint equation, and group the material properties. Show this derivation in 3–4 lines.
3. **Build the candidate list.** Choose 8–15 plausible materials across several families. Fetch their properties following the `material-data` skill into `calcs/materials.csv`, with a source for each row. Typical values are fine for screening; say so.
4. **Run the screen and rank:**
   ```bash
   python scripts/rank_materials.py --db calcs/materials.csv --index stiff-beam --Tmin 80 --exclude ceramic --top 8 --out sel
   python scripts/rank_materials.py --db calcs/materials.csv --index stiff-beam --minimize-cost --top 8 --out sel_cost
   ```
   Run both the mass and the cost version unless the user cares about only one.
5. **Apply judgment the index can't capture**: manufacturability at the expected volume, joining, corrosion, availability, fatigue behaviour, anisotropy (CFRP UD), and brittleness (ceramics, cast iron). Cut the list to 3 candidates.
6. **Report**: function/constraints/objective table → index derivation → ranked table (relative index, cost/kg) → chart `sel_chart.png` → recommendation with runner-up and the trade-off between them.

## Notes
- No material database ships with this skill. Every value comes from a cited source in `calcs/materials.csv` (`material-data` skill). Its units are GPa, kg/m³, MPa and $/kg.
- Before final design, replace the screening values for the chosen material with specification minimums for the exact grade and temper.
