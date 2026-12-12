"""freecad-robust-mcp plus our own tools, served as one MCP server.

Every tools/*.py (built-in) and /work/tools/*.py (yours) registers extra tools on the
same server object, so they share its paired FreeCAD connection. Files starting with
"_" are skipped.
"""

import importlib.util
import pathlib
import sys

from freecad_mcp.server import main

for folder in (pathlib.Path(__file__).parent / "tools", pathlib.Path("/work/tools")):
    for path in sorted(folder.glob("[!_]*.py")):
        try:
            spec = importlib.util.spec_from_file_location(f"cad_tool_{path.stem}", path)
            spec.loader.exec_module(importlib.util.module_from_spec(spec))
        except Exception as exc:  # one broken tool file must not take FreeCAD away
            print(f"Skipping tool file {path}: {exc!r}", file=sys.stderr)

main()
