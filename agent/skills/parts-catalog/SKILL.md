---
name: parts-catalog
description: Find parts and earlier designs to reuse in the user's folder with the find_parts tool, identify files that aren't described yet, and keep /work/parts/catalog.md up to date (what each part is, part number, source, ratings, interfaces). Use before modelling any part, after downloading a part, and when a design finishes a stage.
---

# Parts catalogue

**Tool:** `find_parts(query)`. It searches every STEP, IGES, STL and FreeCAD file in `/work`, in this order:
1. the file's entry in `/work/parts/catalog.md`;
2. the names stored in the file;
3. its measured size: bounding box, volume, and bore or shaft diameters.

## Search before you model
1. Call `find_parts` with what the part is, e.g. "bearing 20", "motor nema17", "bracket". Also call it with an empty query when the folder is small, to see everything.
2. **Catalogued** results tell you what each part is. Check its interfaces and ratings against the requirements.
3. **Uncatalogued** results show only names and size. To identify one:
   - read its stored names (manufacturers often put the part number there);
   - compare its size and diameters with what you need;
   - if it still looks relevant, `import_step` it and take a screenshot.

   Then add an entry marked `identified by the agent, confirm`. Ask the user about anything you can't tell.
4. If nothing fits, look for a stock part on the web (AGENTS.md, *Standard and bought-in parts*). Model a new part only after that.

## Entry format
One section per file. The heading is the path relative to `/work`:
```
## parts/<file>.step
- **What:** <kind of part, in words someone would search for>
- **Part number:** <maker and part number, or "custom">
- **Source:** <datasheet or download URL, date> | <designs/<name>/report.md for our own designs>
- **Key data:** <dimensions and ratings that matter, copied from the source with units>
- **Material:** <grade and temper, if known>
- **Interfaces:** <what mates with it: bores and fits, bolt pattern, shaft, mounting face>
- **Status:** <bought part | reused | preliminary | detailed | manufacturing-ready>
```
Copy every number from the datasheet or report. Never fill in remembered values; leave a field out instead.

## When to write entries
- **After downloading a part** into `/work/parts/`: add its entry straight away, with the datasheet URL.
- **When the user hands over a part:** ask what it is if the name doesn't say, then add the entry.
- **When a design finishes a stage:** add or update the entry for `designs/<name>/<name>.step`. Give its status and interfaces, and link its report, so later designs can reuse it.
- **Stale entries:** `find_parts` lists entries whose file is gone under `catalogue_entries_without_file`. Fix or remove them.
