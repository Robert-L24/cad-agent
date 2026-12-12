"""List CAD files to reuse: catalogue entry, names stored in the file, measured size (cached).

    python scan.py <folder> [query]     prints JSON

The catalogue is <folder>/parts/catalog.md, one "## <path relative to folder>" section per file.
Measurements are cached in <folder>/parts/.scan-cache.json and redone only when a file changes.
"""

import os
import sys

OUT = os.fdopen(os.dup(1), "w")  # the JSON goes here
os.dup2(2, 1)  # FreeCAD and OpenCASCADE print to stdout; send that to stderr
sys.path.append("/opt/freecad/lib")
import FreeCAD  # noqa: E402,F401  first: its start-up deletes names in this module, and Part/Mesh crash without it

import json  # noqa: E402
import pathlib  # noqa: E402
import re  # noqa: E402
import zipfile  # noqa: E402

import Mesh  # noqa: E402
import Part  # noqa: E402

EXTENSIONS = {".step", ".stp", ".iges", ".igs", ".stl", ".fcstd"}
MAX_RESULTS = 200


def catalog(root):
    path, entries, key = root / "parts" / "catalog.md", {}, None
    if path.exists():
        for line in path.read_text(errors="replace").splitlines():
            if line.startswith("## "):
                key = line[3:].strip().strip("`").removeprefix(f"{root}/")  # relative path; absolute is accepted too
                entries[key] = []
            elif key:
                entries[key].append(line)
    return {k: "\n".join(v).strip() for k, v in entries.items()}


def stored_names(path):
    """STEP product names, or FreeCAD object labels (read from the zip, without opening the document)."""
    if path.suffix.lower() in (".step", ".stp"):
        with open(path, "rb") as f:
            text = f.read(20_000_000).decode("latin-1")
        found = re.findall(r"\bPRODUCT\s*\(\s*'([^']*)'", text)
    elif path.suffix.lower() == ".fcstd":
        with zipfile.ZipFile(path) as z:
            text = z.read("Document.xml").decode("utf-8", "replace")
        found = re.findall(r'<Property name="Label"[^>]*>\s*<String value="([^"]*)"', text)
    else:
        return []
    return sorted({n for n in found if n.strip()})[:50]


def measure(path):
    """Bounding box, volume and cylinder diameters, by FreeCAD's kernel without its GUI."""
    if path.suffix.lower() == ".fcstd":
        return {}  # not opened: the design folder's .step export carries the geometry
    if path.suffix.lower() == ".stl":
        shape = Mesh.Mesh(str(path))
        diameters = []
    else:
        shape = Part.read(str(path))
        diameters = sorted({round(2 * f.Surface.Radius, 2) for f in shape.Faces if isinstance(f.Surface, Part.Cylinder)})
    bb = shape.BoundBox
    return {"bbox_mm": [round(bb.XLength, 2), round(bb.YLength, 2), round(bb.ZLength, 2)],
            "volume_mm3": round(shape.Volume, 1), "cylinder_diameters_mm": diameters[:40]}


def main():
    root = pathlib.Path(sys.argv[1])
    words = (sys.argv[2] if len(sys.argv) > 2 else "").lower().split()
    cache_path = root / "parts" / ".scan-cache.json"
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    entries = catalog(root)
    parts, seen = [], set()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))  # skips .sessions, .claude, .git
        for name in sorted(filenames):
            path = pathlib.Path(dirpath, name)
            if path.suffix.lower() not in EXTENSIONS:
                continue
            rel = str(path.relative_to(root))
            seen.add(rel)
            stat = path.stat()
            info = cache.get(rel)
            if not info or info["mtime"] != stat.st_mtime or info["bytes"] != stat.st_size:
                info = {"mtime": stat.st_mtime, "bytes": stat.st_size}
                try:
                    info |= {"names": stored_names(path), **measure(path)}
                except Exception as exc:  # one unreadable file must not stop the scan
                    info |= {"names": [], "error": f"{type(exc).__name__}: {exc}"}
                cache[rel] = info
            entry = entries.get(rel)
            text = " ".join([rel, entry or "", *info.get("names", [])]).lower()
            if all(w in text for w in words):
                parts.append({"path": rel, "catalogued": entry is not None, "entry": entry,
                              **{k: v for k, v in info.items() if k not in ("mtime", "bytes")}})
    cache = {k: v for k, v in cache.items() if k in seen}
    try:
        cache_path.parent.mkdir(exist_ok=True)
        cache_path.write_text(json.dumps(cache))
    except OSError:
        pass  # read-only folder: still answer, just without the cache
    parts.sort(key=lambda p: (not p["catalogued"], p["path"]))
    missing = sorted(set(entries) - seen)
    OUT.write(json.dumps({"folder": str(root), "query": " ".join(words), "count": len(parts),
                          "parts": parts[:MAX_RESULTS], "truncated": len(parts) > MAX_RESULTS,
                          "catalogue_entries_without_file": missing}, indent=1))
    OUT.flush()


if __name__ == "__main__":
    main()
