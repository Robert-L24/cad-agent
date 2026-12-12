# Third-party notices

## BaratiLab mechanical-engineering-skills

The following skills in `skills/` are copied from https://github.com/BaratiLab/mechanical-engineering-skills
(commit 119b1a946e2ea43784f5d045057b59757a1a7dd1):
- design-review-package
- dfm-review
- drawing-gdt-review
- engineering-calc-report
- linkage-synthesis
- machine-element-sizing
- material-selection
- mechanics-visuals
- quick-fea
- thermal-fluids-calc
- tolerance-stackup

Changes: a few lines in the SKILL.md files:
- They name the MCP tool in `tools/` that runs each skill's script.
- They say that the packages are preinstalled.
- They point to FreeCAD instead of CadQuery and other skills not included here.
- Reports are written as Markdown files.

Also, so that no material property tables ship with this agent:
- `material-selection/references/materials.csv` and `machine-element-sizing/references/materials.md` were removed;
- `material-selection/scripts/rank_materials.py` reads the candidate materials from a `--db` CSV with cited sources, treats blank or missing columns as not looked up, and passes each row's `source` through.

The other scripts are unchanged.

```
MIT License

Copyright (c) 2026 Amir Barati Farimani

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
