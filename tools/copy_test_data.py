"""Fill in the test data of an example project in cmf_examples from its live project
and the standard CMF.

Copies each file listed in tools/test_data/<project>.txt (paths relative to
the project root) from the live Nextcloud project
(~/Nextcloud/Projects/2026/<project>) into cmf_examples/<project>. The live
project is only read, never written to.

The layer files (312_Layer_files/3121_arcpro) come from the standard CMF
instead (../default-crash-move-folder/20YYiso3nn, only read), never from
live: the standard CMF's layer file names were made consistent in Nov 2026,
and future responses will start with its files. On every run that folder is
made the same as the standard CMF's: files added, replaced if different,
and removed if the standard CMF doesn't have them (except LOCAL_CHANGES).

The templates in 32_Map_Templates/321_arcpro and the default geodatabase and
toolbox in 6_Pro_Default_Files also come from the standard CMF, by hand (see
cmf_examples/README.txt, "Making a new example project").

Other files: by default only missing ones are copied. With --refresh, files
whose size differs from the live copy are replaced too, except the files in
LOCAL_CHANGES, which are deliberately different in the test copy.

Usage (any Python 3.9+, no extra packages):
    python tools/copy_test_data.py 2026-ven-001 [--refresh] [--live LIVE_PROJECT_FOLDER]
"""

import argparse
import filecmp
import shutil
from pathlib import Path

LIVE_PROJECTS = Path.home() / "Nextcloud/Projects/2026"
REPO = Path(__file__).resolve().parent.parent
MANIFESTS = Path(__file__).resolve().parent / "test_data"
STANDARD_CMF = REPO.parent / "default-crash-move-folder/20YYiso3nn"

LAYER_FILES = "GIS/3_Mapping/31_Resources/312_Layer_files/3121_arcpro/"

# Edited in the test copy (see README.md); never overwritten from the live
# project or the standard CMF.
LOCAL_CHANGES = {
    "2026-ven-001": {
        "event_description.json",                         # language es; English and _ES texts; donors listed
        "GIS/2_Active_Data/211_elev/ven_elev_hsh_ras_s1_gmted_pp_250m.tif",  # remade: multidirectional, generalised
    },
    "2026-moz-001": {
        "event_description.json",                         # hazard_category Flood added
        "GIS/2_Active_Data/211_elev/moz_elev_hsh_ras_s0_gmted_pp_250m.tif",  # remade: live's holds elevations
    },
    "2026-npl-001": {
        "GIS/2_Active_Data/211_elev/npl_elev_dem_ras_s0_srtm_pp_elevation90m.tif",  # masked to admin 0
        "GIS/2_Active_Data/211_elev/npl_elev_hsh_ras_s0_srtm_pp_hillshade90m.tif",  # masked to admin 0
    },
}


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("project", help="folder name in cmf_examples, e.g. 2026-ven-001")
    parser.add_argument("--live", type=Path, help="live project folder (default: Nextcloud)")
    parser.add_argument("--refresh", action="store_true",
                        help="also replace files that differ from the live project")
    args = parser.parse_args()
    manifest = MANIFESTS / f"{args.project}.txt"
    if not manifest.is_file():
        raise SystemExit(f"No list of files for {args.project}: {manifest}")
    live = args.live or LIVE_PROJECTS / args.project
    if not live.is_dir():
        raise SystemExit(f"Live project not found: {live}")
    test_project = REPO / "cmf_examples" / args.project
    local_changes = LOCAL_CHANGES.get(args.project, set())

    copied = kept = 0
    missing = []
    for line in manifest.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        source, target = live / line, test_project / line
        if not source.is_file():
            missing.append(line)
            continue
        if target.is_file():
            unchanged = target.stat().st_size == source.stat().st_size
            if not args.refresh or unchanged or line in local_changes:
                kept += 1
                continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        copied += 1

    # Layer files: the same as the standard CMF's.
    standard = STANDARD_CMF / LAYER_FILES
    if not standard.is_dir():
        raise SystemExit(f"Standard CMF layer files not found: {standard}")
    target_folder = test_project / LAYER_FILES
    target_folder.mkdir(parents=True, exist_ok=True)
    wanted = {f.name for f in standard.iterdir() if f.is_file()}
    removed = 0
    for target in target_folder.iterdir():
        if (target.is_file() and target.name not in wanted
                and LAYER_FILES + target.name not in local_changes):
            target.unlink()
            removed += 1
    for name in sorted(wanted):
        source, target = standard / name, target_folder / name
        if LAYER_FILES + name in local_changes and target.is_file():
            kept += 1
        elif target.is_file() and filecmp.cmp(source, target, shallow=False):
            kept += 1
        else:
            shutil.copy2(source, target)
            copied += 1
    if removed:
        print(f"Removed {removed} layer file(s) the standard CMF doesn't have.")

    print(f"Copied {copied}, kept {kept}.")
    if missing:
        print("Not found in the live project:")
        for line in missing:
            print("  -", line)


if __name__ == "__main__":
    main()
