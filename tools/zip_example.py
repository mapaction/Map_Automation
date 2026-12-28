"""Zip an example project from cmf_examples for uploading to Google Drive.

Leaves out the symlinks to the script (set up by hand, see
cmf_examples/README.txt), the script's outputs and ArcGIS Pro / Python
clutter. The project folder itself is not changed.

Usage (any Python 3.9+, no extra packages):
    python tools/zip_example.py 2026-ven-001 [OUTPUT_ZIP]
    python tools/zip_example.py 2026-ven-001 --tester
The zip goes next to the repository by default (../2026-ven-001.zip).

--tester makes a zip for people who only run the script
(../2026-ven-001_tester.zip): it also holds real copies of the script, its
settings file (with TEST_MODE = False) and run_map_automation.bat in
GIS/7_Python/map_automation, so unzipping and double-clicking the .bat is
all they need to do.
"""

import argparse
import os
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKIP_DIRS = {"__pycache__", ".ipynb_checkpoints", ".backups", "Index",
             "GpMessages", "ImportLog"}
OUTPUT_DIRS = {"33_Map_Projects", "34_Map_Products_MapAction"}  # keep .gitkeep only
SCRIPT_FOLDER = "GIS/7_Python/map_automation"
SCRIPT_FILES = ["map_automation_pro.py", "map_automation_pro_config.py",
                "run_map_automation.bat"]


def script_files():
    """The script files from the repo root, as (name, bytes), with TEST_MODE
    turned off in the settings file. Bytes, so the .bat keeps its CRLFs."""
    files = []
    for name in SCRIPT_FILES:
        data = (REPO / name).read_bytes()
        if name == "map_automation_pro_config.py":
            old, new = b"\nTEST_MODE = True", b"\nTEST_MODE = False"
            if data.count(old) != 1:
                raise SystemExit(f"Expected one 'TEST_MODE = True' line in {name}")
            data = data.replace(old, new)
        files.append((name, data))
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("project", help="folder name in cmf_examples")
    parser.add_argument("output", nargs="?", type=Path)
    parser.add_argument("--tester", action="store_true",
                        help="include the script, settings (TEST_MODE off) and .bat")
    args = parser.parse_args()
    source = REPO / "cmf_examples" / args.project
    if not source.is_dir():
        raise SystemExit(f"Not found: {source}")
    suffix = "_tester" if args.tester else ""
    output = args.output or REPO.parent / f"{args.project}{suffix}.zip"

    count = 0
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for root, dirs, files in os.walk(source):
            folder = Path(root)
            name = folder.relative_to(source.parent).as_posix()
            dirs[:] = [d for d in dirs
                       if d not in SKIP_DIRS and not (folder / d).is_symlink()
                       and folder.name not in OUTPUT_DIRS]
            z.write(folder, name + "/")  # keeps empty folders
            for f in files:
                path = folder / f
                if path.is_symlink() or f.endswith((".lock", ".pyc")):
                    continue
                if folder.name in OUTPUT_DIRS and f != ".gitkeep":
                    continue
                z.write(path, f"{name}/{f}")
                count += 1
        if args.tester:
            for f, data in script_files():
                z.writestr(f"{args.project}/{SCRIPT_FOLDER}/{f}", data,
                           compress_type=zipfile.ZIP_DEFLATED)
                count += 1
    print(f"{count} files -> {output} ({output.stat().st_size / 1e6:.0f} MB)")


if __name__ == "__main__":
    main()
