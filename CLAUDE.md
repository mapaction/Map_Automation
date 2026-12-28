# CLAUDE.md

Development repo for MapAction's ArcGIS Pro map automation script. Read
README.md first for the user-facing picture.

## Key facts

- **Files:** at the repo root. Each example project links to them with
  **symlinks** in `cmf_examples/<project>/GIS/7_Python/map_automation/`.
  Edit the root files only.
  - `map_automation_pro.py`: the script users run with `propy.bat`, from
    that folder. All the functions; `main()` at the end calls the run steps
    in turn (`start_run`, `find_data`, `ask_questions`,
    `check_before_building`, `clear_old_outputs`, `build_maps`). Users are
    not Python users: keep the printed messages plain.
  - `map_automation_pro_config.py`: settings.
  - `run_map_automation.bat`: double-click launcher for non-Python users.
    Finds Pro's `InstallDir` in the registry (HKLM, then HKCU; default
    `C:\Program Files\ArcGIS\Pro\`; piped through
    `%SystemRoot%\System32\find.exe`, as a bare `find` can be Git's), runs the script from `%~dp0` (the
    link's folder, not the target's, so a symlinked `.bat` finds the
    example project) and pauses at the end. CRLF line endings
    (`.gitattributes`). Write it with the Write tool, not Git Bash, which
    rewrites `nul` as `/dev/null`. Test: pipe answers into `cmd /c` the `.bat`.
  - `cmf_examples/`: example projects, downloaded from Google Drive and not
    tracked by git (see "The test copy").
- **Not a notebook, and never run inside ArcGIS Pro.** In Oct 2026 it was a
  Jupyter notebook in `71_Jupyter` for a while. Inside Pro,
  `aprx.deleteItem` on the new (not the open) project hung with no error,
  in both the live and test projects; the same code runs fine from
  `propy.bat`. The user then chose a script, directly in `7_Python` (not
  `72_Scripts`, which the standard CMF lacks). Also found
  then: a Pro notebook's working directory is the user's home folder and
  isn't on `sys.path`; and Pro follows a symlinked `.aprx`, resolving its
  relative paths from the link's target (it created
  `C:\Users\hmatc\6_Pro_Default_Files`).
- **Constraint:** standard library + ArcGIS Pro's `arcgispro-py3` env only
  (an organisational rule). No pip/conda packages in the script. If a task
  has an easier solution outside this (e.g. geopandas), **ask the user
  first** rather than using it.
- **Symlinks on Windows:** Developer Mode is on. Create links with
  `cmd /c mklink`; PowerShell 5.1's `New-Item -ItemType SymbolicLink` still
  demands admin. The links are not in git (see "The test copy"); the
  commands are in `cmf_examples/README.txt`.

## The three folders

A **Crash Move Folder (CMF)** is MapAction's standard folder structure for one
disaster response (e.g. `2026-ven-001`). Three related folders are involved:

| Folder | Role | Rule |
|---|---|---|
| `C:\Users\hmatc\Documents\repos\Map_Automation` (this repo) | Where the script is developed and tested, against cut-down CMF copies in `cmf_examples/`. | Work here. |
| `C:\Users\hmatc\Nextcloud\Projects\2026\2026-ven-001` | The **live** CMF for the Venezuela response, synced to MapAction colleagues via Nextcloud. Source of the test copy's files. | **Read only.** |
| `C:\Users\hmatc\Documents\repos\default-crash-move-folder` | The **standard CMF** (git repo `mapaction/default-crash-move-folder`), the starting point for every new response. Its template project folder is `20YYiso3nn/`. | Don't touch during development. |

**Release route:** when the user is happy with the script, it is copied by
hand from this repo into the standard CMF (repo 3), so future responses start
with it. This is a deliberate plain copy, not a git submodule or similar. The
copy must be real files, not symlinks. Only do this when the user asks. Repo 3
already holds older automation material (e.g.
`GIS/3_Mapping/31_Resources/318_Python_scripts/map_automation_*.py`); ask the
user what replaces what before copying.

**Templates (decided Nov 2026):** the script uses the standard CMF's 2025
layouts (felpave's `landscape_a0/a3/tabloid.pagx`, `portrait_*`), not the
`*_marginalia_*` layouts made during the Venezuela notebook work, which are
gone from the test copy (still in live; leave them). The base project is
`arcpro_templates_automation.aprx` (was `..._test.aprx`), kept in the
standard CMF because the script needs one; it is empty (no maps or
layouts). On the user's branch `add-map-automation-notebook` of repo 3
(commits `b455c66`, `24c1ec2`, `634065c`, 12 Nov 2026, `4e47ec2` and `ff6b6bd`;
all of the branch pushed to the user's fork `fork` =
`MapActionHarryMD/default-crash-move-folder` on 27 Dec 2026, its upstream;
not to `mapaction`'s `origin`, no pull request)
the changes from `master` are:
that base project added, with its maps and old layouts removed; the notebook and
`blank_template_for_running_Jupyter_automation.aprx` removed; at the
user's request, the A3 and tabloid layouts given a 5 mm taller disclaimer
box (17 mm; the elements above it moved up 5 mm) and a 35 mm wide QR
caption box as tall as the QR code (both edited as JSON, keeping Pro's
formatting; nothing else changed); and the layer file renames (see
"Known gaps"); and `.ipynb_checkpoints/` added to `.gitignore` (24 Nov
2026; the old notebooks' leftover checkpoints were deleted). Then `ff6b6bd` (26 Nov 2026, user's
decision): `admn_adx_py_all_reference` and `_location.lyrx` given the
small-territory label rule (README "Layer file names"), formerly a Venezuela
test copy edit. Then `6c51626` (9 Dec 2026, user's request): the shake
intensity `evnt_shk_py_usgs.lyrx` and `.qlr` standardised to USGS
ShakeMap's format (see "Known gaps", MA803). Then `603bf5a` (9 Dec 2026,
user's design): `elev_hsh_ras_all.lyrx` given Multiply blending and a fixed
0-180 stretch (see "Known gaps", Hillshade). Then `ff825e4` (9 Dec 2026),
`b4c26c8` and `7ea7666` (10 Dec 2026, user's design): every road layer file
replaced by one per source and class, and `tran_rrd_ln_osm` added (see
"Known gaps", Roads). Then `8a5c27b` (10 Dec 2026, user's request):
`popu_pop_ras_all.lyrx` added (see "Known gaps", Population). (Motorways
were briefly made blue the same day; the user reverted to red.) Then
`257c4d4` (27 Dec 2026, user's request): `evnt_fld_py_all.lyrx` added
(see "Known gaps", Floods). The base project is emptied but not tidied with
`tools/clean_template.py` (see "Known gaps"). The
test copy's layouts and base project come from repo 3, not live (not in
the manifest). The 2025 layouts' maps keep 16 Myanmar layers from the
project they were made in; `clear_imported_layers` removes them.

Because the script will run inside the standard CMF structure, it must keep
relying only on that structure (`cmf_description.json`,
`event_description.json`, the standard folder names), never on anything
specific to this repo or to Venezuela.

### The live project: never touch it

`C:\Users\hmatc\Nextcloud\Projects\2026\2026-ven-001` is synced to other
people. **Never write, edit, run the script against, or open its `.aprx`
files with arcpy** (that can leave lock files). To read inside a live
`.aprx`/`.pagx`, open it as a zip or JSON file instead.

### The test copy

`cmf_examples/2026-ven-001` is a cut-down copy with the same structure.
**Nothing in `cmf_examples/` is tracked by git** except
`cmf_examples/README.txt` (the Google Drive download links and setup
steps). The example projects are zipped and kept on Google Drive; locally,
the folder is unzipped there and the symlinks are made by hand.

- `python tools/copy_test_data.py <project>` updates a test copy from its
  live project (reads the files in `tools/test_data/<project>.txt`). Files
  deliberately edited in a test copy are listed in README.md and in
  `LOCAL_CHANGES` in the tool, and are never overwritten. If the script
  starts using a new file, add it to each project's list.
- More examples (Nov 2026): `2026-moz-001` and `2026-npl-001`, from the
  live `Nextcloud/Projects/2026/` projects of the same names (**read
  only**, like Venezuela's), made the same way: data from live via the
  tool; `.pagx`, base project, `Default.tbx` and `MapActionDefault.gdb`
  from the standard CMF; base project tidied with `clean_template.py`;
  `TEST_ENVIRONMENT.txt`; symlinks. Venezuela's hillshade was remade
  (Dec 2026, user's choice; README "Files deliberately different": live's
  lacked a degrees-to-metres scale); a QGIS comparison project of the
  candidates is on the user's Desktop (`ven_hillshade_demo`). Local edits, Nepal only (Nov 2026, user's request: what the data scramble should have done): DEM and hillshade masked to the country; boundary lines split into one file per admin level; what they lack
  (Mozambique's layer file names, large files left out) is in
  README.md. All layer files come from the standard CMF, not live. Steps in
  `cmf_examples/README.txt`.
- After changing an example, `python tools/zip_example.py 2026-ven-001`
  writes `../2026-ven-001.zip` (no symlinks, outputs or clutter) for
  Google Drive. Upload with rclone (set up Nov 2026): remote `gdrive:`,
  scope `drive.file` (it only sees files it uploaded), exe at
  `%LOCALAPPDATA%\Microsoft\WinGet\Links\rclone.exe` (may not be on PATH).
  Ask the user before each upload. The user's folder (the zips get its
  sharing): `rclone copy ..\2026-ven-001.zip gdrive:
  --drive-root-folder-id 1auF9PEoyUWLgyvp3YEsLJoin4JLtnSqO`, run from
  PowerShell (replaces the file, keeping its link). `--tester` (27 Dec 2026)
  writes `../<project>_tester.zip` for end users with no repo: it adds
  real copies of the script, the config (`TEST_MODE = False`) and the
  `.bat` to `GIS/7_Python/map_automation/`, so unzip + double-click is
  all they do. Venezuela's and Mozambique's are on Drive (links in
  `cmf_examples/README.txt`); remake and re-upload them after changing
  the script or the examples. **Never read
  `%APPDATA%\rclone\rclone.conf` or print its contents** (it holds the
  user's Google token); never run `rclone config show`. If the link
  changes, update `cmf_examples/README.txt`. The remote uses rclone's
  shared client ID, which Google is retiring during 2026; if uploads
  start failing with an auth error, the user needs their own client ID
  (rclone.org/drive/#making-your-own-client-id), set up by them, not
  through this conversation.
- Since the examples aren't in git, changes to them (e.g. a `LOCAL_CHANGES`
  file) don't show in `git status` or diffs. Mention them to the user so
  the Drive copy gets updated.

## Running and testing

The questions (event area, projections, a layout per view) are answered on
stdin. For the standard test, pipe in the answers (1 = event area automatic,
UTM 19N, location map = same, layout 2 = `landscape_a3` for the national
maps, 2 again for the event map); it builds the maps in `MAPS_TO_RUN` (now
MA801 to MA806, all English; MA901, Spanish, needs Venezuela's `_ES`
texts). For Mozambique (`hazard_category` Flood, added in the test copy,
Dec 2026) the answers are `"2", "MZ06, MZ05, MZ03, MZ09, MZ04, MZ02", "2",
"36S", "0", "5", "5"` (admin 1 regions: the user's test choice; UTM 36S,
`portrait_a3` for both views). A run without event maps (Nepal) has no
area question. `--test-datasets` answers the dataset
and feature questions from `tools/test_data/preferred_datasets.json` (see
"Data matching"). If a run stops early with odd answers, a dataset
question probably ate a piped answer: add the layer to that file.

```
Set-Location cmf_examples\2026-ven-001\GIS\7_Python\map_automation
"1", "2", "19N", "0", "2", "2" | & "C:\Program Files\ArcGIS\Pro\bin\Python\Scripts\propy.bat" map_automation_pro.py --test-datasets
```

- PowerShell piping adds a BOM; `ask()` strips it. Piping from Git Bash into
  `propy.bat` has quoting problems, so use PowerShell.
- The user works in Git Bash and has an `open` alias for opening files
  (its definition isn't in `~/.bashrc`). When giving them a command to view
  outputs, use it, with Windows paths, e.g.
  `for f in /c/.../34_Map_Products_MapAction/MA*/v*/*.jpg; do open "$(cygpath -w "$f")"; done`.
  They also like the JPEGs copied to a Desktop folder to look through
  (`mkdir -p /c/Users/hmatc/Desktop/ven_maps && cp .../MA*/v*/*.jpg
  /c/Users/hmatc/Desktop/ven_maps/`, then `open` the folder).
- The project is found by walking up from the script's **unresolved**
  path (`SCRIPT_DIR = Path(__file__).absolute()`, never `.resolve()`), then
  from the working directory, unless `--project` is given. So run the
  symlink inside the example project, not the repo root's file.
- arcpy needs ArcGIS Pro signed in. "The Product License has not been
  initialized" means the user must sign in to Pro; ask them.
- Each map takes about 60 seconds. `TEST_MODE` deletes all MA* outputs first
  (not only the maps being built), so each run gives `v01`; to keep two
  maps' JPEGs, build them in one run. View the JPEG in
  `GIS/3_Mapping/34_Map_Products_MapAction/MA901/v01/` to check the result.
- To inspect a built `.aprx` (broken links, definition queries, labels,
  element text), use `arcpy.mp.ArcGISProject` in a throwaway script outside
  the repo.
- Testing mode refuses to run without `TEST_ENVIRONMENT.txt` in the project
  root. Never create that file in a live project.

## How the script works

- **Project root:** the first folder above the script (or the working
  directory, or `--project`) that holds both `event_description.json` and `GIS/`. (`GIS/` itself holds a blank
  `event_description.json`, which is skipped.)
- **Folders:** from `cmf_description.json`, plus the `3121_arcpro` /
  `321_arcpro` subfolders from the config.
- **Event details:** from `event_description.json`; `language_iso2` (the
  **country language**) is upper-cased for `ADM0_EN`-style fields.
- **Languages** (README "Languages"): each `MapSpec.language` is the **map
  language** (None: English). It sets the marginalia: title and
  summary (written in the `MapSpec`), disclaimer, donor credit and donors
  (`event_description.json` fields, unsuffixed for EN, `_ES` etc. otherwise;
  `check_languages` stops the run if one is missing), legend labels, legend
  headings, "Produced by" and on-page fixed layout text (`TRANSLATIONS`,
  phrases replaced; off-page elements on either side are left alone), data
  sources (`SOURCE_NAMES[source][lang]`; EN None means "from
  06_source.csv"), and the off-page `language` element (`LANGUAGE_NAMES`).
  Admin boundary lines (`admn_adN_ln_*`) in the legend get the country's
  level name from `ADMIN_LEVEL_NAMES[iso3][level]`: "State (Estado)" on
  English maps, the country language's name ("Estado") on others.
  `{admin1}`/`{admin2}` in a `MapSpec` title become the level's
  `"plural"` there ("states"), else "admin-N regions" (`map_title`).
  Admin name fields per level: map language, else country language, else
  `ADMn_NAME` (newer COD data, e.g. Mozambique), else stop
  (`admin_label_fields`); the country name uses the level 0 field
  unless `COUNTRY_NAME` is set. The on-page `country` element (the
  heading above the title) adds the disaster type on every map if the
  event has one (`country_heading`, user's request, 10 Dec 2026):
  "Venezuela (Bolivarian Republic of): Earthquake", translated from
  `TRANSLATIONS` ("Terremoto", Claude's Spanish).
- **Views and disaster types** (README "Views and disaster types", Nov
  2026): `MapSpec.view` is `national` (Main map zoomed to the country,
  `FRAME_EXTENTS`) or `event` (zoomed to the disaster's area:
  `EVENT_AREAS[disaster type]`, computed once per run by `event_area` in
  the Main map projection, clipped to the admin 0 polygons (user's rule), then `zoom_frames` rounds the scale up as
  usual). The disaster type is `hazard_category` from
  `event_description.json` (lower-cased; `DISASTER_TYPE` overrides); `start_run` stops
  with instructions if neither gives one (user's rule, Dec 2026). A map
  code may have one `MapSpec` per `disaster_type`; `maps_for_disaster`
  picks the event's version, else the untyped one, else leaves the code
  out. `expand_layers` keys maps by (code, disaster type); `layers_from`
  prefers the same type. MA803 "Shake intensity" (earthquake; was MA806
  "Macroseismic shakemap" until 10 Dec 2026, user's rename) is MA802 with
  `replace_layers` (reference → thematic admin styles: the user's rule,
  reference only when admin areas are the subject), shake and epicentre,
  and the hillshade directly above the shake (user's request, 10 Dec
  2026, reversing an earlier "no hillshade": its Multiply blending shades
  everything below it; there is no DEM). MA804 to MA806 (10 Dec 2026,
  user's design) are `layers_from` MA803: MA804 the DEM in place of the
  shake (thematic admin styles kept, as the user said "same as MA803");
  MA805 no shake or hillshade, admin 2 lines and polygons added, reference
  admin styles ("follow the logic of MA802"); MA806 the population in
  place of the shake. Titles use `{admin1}`/`{admin2}` as MA801's do. An
  event map needn't show the `EVENT_AREAS` layer: `event_area_specs`
  resolves its data anyway. Shake data must be USGS's
  `mi.shp` format (`PARAMVALUE`); `EVENT_AREAS` queries that field.
  After the data is chosen, `clip_layers_to_land` (in `find_data`)
  replaces the `CLIP_TO_LAND` layers' data with a copy `PairwiseClip`ped
  to `LAND_LAYER`'s world polygons, saved next to it as
  `<name>_ocean_clipped.shp` (user's request, Dec 2026; reused if newer
  than both inputs, except in `TEST_MODE`). The land layer is resolved
  even if no map in the run shows it. `find_candidates` never offers
  `*_ocean_clipped` files. The live MA007 instead used unclipped data cut
  by Pro's map clipping (Map Properties > Clip Layers: custom shape =
  Venezuela, most layers excluded); its hand-made
  `..._micombined_ocean_clipped.shp` (28 Jul) would be reused by a live run
  choosing `micombined`.
  `point_layer_at` warns if a layer stays broken (it can't relink a layer
  file that points at a geodatabase: that's how the shake file's bad link
  was found).
- **Order of a run:** check the config and the event's language fields;
  pick each map's version for the disaster type; resolve the datasets
  (layers with the same pattern share one question) and, for
  `choose_feature` layers (the epicentre), the feature to show (may ask
  questions; the user asked for data questions first), clip the shake
  data to land (`_ocean_clipped` copy) and make the feather; set each map's language and admin name fields
  (`set_languages`); if the run has event maps, ask how their area is
  found (automatic or admin 1 regions: `choose_event_area_method`); ask
  the projections and a layout per view (each
  question shows its area's width/height ratio in the Main map
  projection); clear the old outputs in test mode (stops
  with a message if a file is open in Pro); then build each map. Each of
  these is one run-step function, called in turn by `main()`. Each map
  prints a `progress()` line before each stage, flushed at once, so a stall
  shows where it happened.
- **Building a map:**
  1. `saveACopy` the template, then at once set its home folder (the
     project's own folder) and its default geodatabase and toolbox (the
     standard CMF's empty `GIS/6_Pro_Default_Files/MapActionDefault.gdb` and
     `Default.tbx`). The template's own paths point at the project it was
     made in, so Pro asked for them on every open, and arcpy once created a
     stray `cmf_examples/2025/2025-mmr-001/` folder for them (deleted). If
     that folder reappears, something is using the template's old paths
     again.
  2. Delete its maps and layouts, then `importDocument(pagx)`. The `.pagx`
     brings its own "Main map" and "Location map".
  3. Add the layers and link them to the data (`FIT_STRETCH_LAYERS`, the
     DEM, from a copy of the `.lyrx` written next to the `.aprx`, its
     `stretchStats` and first/last `stretchClasses` set from the raster
     with numpy, on an event map only from the cells in the event's
     area (`raster_window`; user's request, 10 Dec 2026);
     `FIT_CLASS_LAYERS`, the population, likewise (whole raster) with its
     classify colorizer's limits and labels: `adapted_layer_file`). Save and reopen (label classes
     only see the new data's fields after a reopen).
  4. Set the projections, label language (`ADMn_xx` from the map's
     `MapLanguage.label_fields`; a field is only switched if the data has
     it), definition queries
     (`exclude_affected_country` on `ISO3CD`, `only_affected_country` on a
     lower-case ISO3 field) and `labels=False`.
  5. `zoom_frames`: fit each frame to its `FRAME_EXTENTS` layer, multiply,
     then `round_scale_up` (step about scale x `SCALE_ROUNDING_FRACTION`,
     from the 1-2-5 series; always rounds up). `fit_scale_bar`: one division
     of the smallest d x 10^n km at least `SCALE_BAR_MIN_WIDTH` of the page's
     long side wide (so portrait matches landscape), `AdjustFrame`, anchor position restored (keeps the layout's
     alignment), text x `SCALE_BAR_TEXT_SIZE_FACTOR`. Then fill the legend,
     setting `LEGEND_HEADINGS` on the layers (raster colorizer or renderer
     heading; `{cell_size}` filled from the raster, and a heading wider
     than `LEGEND_WRAP_WIDTH_MM` broken before its bracket:
     `legend_heading`) and translating the symbol labels.
  6. CIM styling: white backgrounds on the legend and on every
     `CIMParagraphTextGraphic`, except text in `GROUP_BACKGROUNDS` groups,
     which share one background on the group's own frame (75% opaque);
     the legend's `labelWidth` (points; wraps labels and headings, and cuts
     a word longer than it) from `LEGEND_WRAP_WIDTH_MM`, and its headings
     at the labels' size (user's request, 10 Dec 2026: were 14 pt v 12);
     legend columns from the page shape; legend items hide layer names, and
     headings unless in `LEGEND_HEADINGS`.
  7. Fill in the text elements (off-page ones, metadata for the map export
     tool, are moved left if their new text reaches onto the page:
     `keep_off_page`); grow the `FIT_TEXT_BOXES` boxes upwards for their
     text, moving the elements above them in their group up
     (`fit_text_boxes`); replace the on-page donor logo placeholder
     (picture of `Placeholder_donor_logo.*`) with the `donors` (`donors_ES`
     ...) logos from `event_description.json` (`add_donor_logos`: placeholder deleted, new
     pictures made in its group, sized from each image's shape with Pillow,
     which ships with Pro). Then export.
  8. After the project is closed, `finish_project_file` edits its
     `GISProject.json` (the `.aprx` is a zip): `clean_project_items` drops
     tool/notebook history, broken and duplicate connections, and moves
     paths into another project's `GIS` folder to this one; then
     `open_views_on_start` makes Pro open the Main map, Location map and
     layout as tabs, the maps at their frames' centre and scale. arcpy's
     `openView` only works inside a running Pro, hence the direct edit. If
     Pro ever rejects a project, suspect this step first.
- **Template:** the test copy's template was tidied once with
  `tools/clean_template.py` (same functions; run with `propy.bat`), so it is
  a `LOCAL_CHANGES` file. The standard CMF's template is untouched; the
  script tidies whatever template it is given.
- **Layer names** are set to the config keys (e.g. `admn_ad1_ln_all_reference`)
  so they can be found again. That's why the legend hides layer names and
  shows only the symbol labels.
- **Drawing order** is each `MapSpec.layers` list, top first (layers are
  added at the bottom in turn). The feather is first, so it fades
  everything outside the country; labels always draw above it.
- **Data matching:** `<prefix><pattern>` is globbed in `2_Active_Data/<folder>`.
  The world admin patterns are `_admn_ad[0x]_..`: Venezuela and Nepal have
  `wrl_admn_adx_*`, Mozambique `wrl_admn_ad0_*` (same fields).
  If several files match, `PREFERRED_DATASETS` is checked, else the
  user is asked (`PREFERRED_SUPPLIER = "ine"` was removed, Dec 2026: too
  Venezuela-specific; the user wants to choose). `PREFERRED_DATASETS` is
  empty in the config (Nov 2026, user's choice), so a plain run asks, as
  in a real response. Claude's own choices for each example are in
  `tools/test_data/preferred_datasets.json` (keyed by project folder name),
  added by `--test-datasets` (refused without `TEST_ENVIRONMENT.txt`; found
  via the script's **resolved** path, so only from the repo). Each project
  has `datasets` (layer: file) and `features` (layer: definition query,
  for `PREFERRED_FEATURES`). Add an entry there when a new example or
  layer brings a new question.
- **Layer choices** (Dec 2026, user's design; README "Settings"):
  `LAYER_CHOICES` in the config groups layer files for one concept from
  different sources (Natural Earth / OSM: `stle_stl_pt_cap-city`,
  `tran_rds_ln_1prm`, `tran_rds_ln_2sec`, `phys_riv_ln`, `phys_lak_py`;
  railways `tran_rrd_ln`: OSM files match both members' patterns and get
  the first, `tran_rrd_ln_osm`). Motorways `tran_rds_ln_0mtw` (Dec 2026,
  user's design): Natural Earth primary roads / OSM motorway, as Natural
  Earth's primary class includes motorways; a layer may be in several
  choices, and if two choices on one map pick the same layer,
  `apply_layer_choices` keeps the upper one (with a note). Other OSM-only
  classes (`_3trt` etc.) are plain layers: on a map whose primary roads
  are Natural Earth they would still draw from OSM data if it exists (no
  national map has roads yet).
  Maps list the choice name; `find_data` (`resolve_layer_choices`) offers
  every file matching any member's pattern, **once per view**, and
  `apply_layer_choices` puts the matching member's name in the maps'
  layers, so later steps only see real layer names. The chosen
  `LayerSpec` has its `view` set (internal field), as one member may get
  different files in the two views; `build_maps` filters on it.
  `PREFERRED_DATASETS` entries for a choice may be `{view: file}`.
  **Testing rule (user's, Dec 2026):** assume the user picks OSM for maps
  at scales larger than 1:2,000,000 (event maps: Venezuela's MA803 to MA806 are
  1:900,000), Natural Earth otherwise (all national maps: Venezuela
  1:5,200,000, Mozambique 1:4,800,000, Nepal 1:2,100,000); railways too.
  `preferred_datasets.json` follows it, with one exception (user's choice,
  10 Dec 2026): Venezuela's event view (MA803 to MA806) uses Natural Earth for
  rivers and lakes (roads and railways stay OSM).
- **Feather (`carto_fea_py_all`):** not globbed. `make_feather` erases the
  chosen admin 0 polygon from `FEATHER_BACKGROUND` (the Data Scramble
  toolbox's "2.1 Create Feather" logic) into `207_carto`, and `style_feather`
  replaces the `.lyrx` symbol with stacked offset white fills (page points),
  fill n at 1/(steps - n) opacity so the fade rises linearly to a 100%
  outer fill (Dec 2026, user's request: was 21 fills at 15% over 200 pt;
  now 10 fills, 10 pt apart. Rings drawn as strokes were tried first, for
  speed, but left holes: don't go back to them). The standard `.lyrx` expects old `xpar` ring data, so
  it is deliberately ignored. See README.md.
- **Data naming:**
  `geoext_category_theme_geom_scale_source_permission_free`. The source is
  the part before the permission code (the scale part is sometimes missing).
  Its name on the map comes from the project's `06_source.csv` (found via
  `data_nc_definition` in `cmf_description.json`), else `SOURCE_NAMES`.
  The live and standard CMF copies of `06_source.csv` differ (the live one
  lacks `gmted` and `un`); the test copy has the live one.

## Known gaps / open questions

- The live project has a plain copy of the script, config (with
  `TEST_MODE = False`) and `.bat` in `GIS/7_Python/map_automation/`,
  copied on 23 Oct 2026, not yet run there. The old notebook folder and the
  half-built `MA901-v14`/`v15` from the notebook tries were deleted (at
  the user's request), so its next MA901 is `v14`. Writing to live needs
  the user's say-so each time; the live copy doesn't update itself.
  Last copied: `map_automation_pro.py` from commit `639e2e6`.
- Decided by the user (Oct 2026): the live `event_description.json`,
  whose disclaimer and donor credit are in Spanish although `language_iso2`
  is `en`, is not to be translated by Claude. (Nov 2026: the off-page
  `language` element is now set from the map language, replacing an
  October decision to leave it.) The live file's `language_iso2` is `en`,
  so an English map there would stop (no `ADM1_EN`, no fallback); the test
  copy says `es`. Tell the user before a live run.
- At release, the script goes in the standard CMF's
  `20YYiso3nn/GIS/7_Python/map_automation/` (a new folder; `7_Python`
  itself exists).

- Layer file names changed in the standard CMF (Nov 2026, user's rules;
  README "Layer file names"), committed on branch
  `add-map-automation-notebook` as `634065c`: renames (`port`→`por`, `lake`→`lak`, `eqsi`→`shk`,
  `lcov`→`lnd`, `inset`→`location`, `tran_rrd_ln_osm`→`_all`, with the
  matching `3124_qgis/*.qlr`), four added from live Venezuela
  (`admn_ad0_py_all_location`/`_thematic` with labels switched to
  `ADM0_EN`, `admn_ad1_ln_all_location`, `tran_rds_ln_natearth_prim-sec`),
  `complete_symbology_list.txt` and `symbology_analysis.txt` deleted.
  `tran_rrd_ln_all` was made a single symbol renderer (JSON edit); the
  QGIS railway style still classifies on `fclass`.
- Hillshade (Dec 2026, user's design): in MA801 `elev_hsh_ras_all` is
  drawn **above** the DEM with Multiply blending, at 100% opacity; the DEM
  keeps its layer file (30% transparent, auto-fitted stretch). The standard
  CMF's `elev_hsh_ras_all.lyrx` was edited as JSON (Pro's formatting kept;
  `603bf5a`): `blendingMode` Multiply, `stretchType`
  MinimumMaximum with a custom 0-180 range (was standard deviations n 2.5,
  from statistics that could be the stored Bangladesh ones). 180 is flat
  ground's value in a hillshade with the usual 45° sun (255 x sin 45°), so
  with Multiply flat land is white (not darkened) and only shaded slopes
  darken; it holds for hillshades made that way (Venezuela's and, 27 Dec 2026,
  Mozambique's test ones; Nepal's live one was made otherwise: user said
  leave it). Mozambique's live `_hsh_` file is really elevations, so its
  test copy's was remade like Venezuela's (README "Files deliberately
  different"; a `LOCAL_CHANGES` file). Copied to the
  three test copies (and in the Drive zips since 27 Dec 2026). Its `.qlr` twin is unchanged (0-254,
  normal blend).
  The user considered Pro's Shaded Relief renderer and dropped it: its
  legend labels (0-255) can't be set. Lakes stay two files
  (`phys_lak_py_natearth`, `phys_lak_py_osm`): the user reversed an `all`
  merge because OSM's style filters on `fclass`. The same commit includes
  the user's rename `stle_stl_pt_osm_cap .lyrx` (stray space) →
  `stle_stl_pt_osm_cap.lyrx`. The live Venezuela copy (still
  `lge-med`) breaks; the user accepted this.
- MA002 to MA004 were removed (26 Nov 2026, user's request: stale; in git
  history). MA802 (MA801 without the DEM and hillshade) replaced them;
  run for Mozambique only. Maps can derive their layers from another map
  (`layers_from`, `remove_layers`, `replace_layers`, `add_layers`: each
  added layer goes directly above a named one), expanded into a full
  `layers` list by `expand_layers` in `validate_config`, so the rest of the
  script only sees `layers`.
- The choices in `tools/test_data/preferred_datasets.json` were picked by
  Claude for testing (Mozambique's airports: undated `ourairports` file over
  the `_20260131` one; confirm with the user).
- The feather is not yet on the Location map (its `LayerSpec` is commented
  out). Its width was doubled in Nov 2026 (`FEATHER_STEP_PT` 5 to 10) at the
  user's request, then halved to 100 pt in Dec 2026.
- The live `event_description.json` has `"donors": []`, so a live run would
  remove the logo placeholder rather than show the US flag its maps use.
  The test copy lists `"the United States"`. Tell the user before a live run.
- Donor logos are tested on `landscape_a3` only. The other A3 and tabloid
  layouts have the same `Logo - Placeholder`; the A0 layouts have none.
- The layout boxes fit the test copy's English and Spanish disclaimer
  (four lines) and QR caption. A longer disclaimer would be cut off.
- The standard CMF's `carto_fea_py_all.lyrx` still has the old `xpar`
  symbol. The script doesn't need it changed, but the user may want to.
- The opening tabs and project tidying (step 8) are checked with arcpy only;
  the user has yet to confirm the result in ArcGIS Pro.
- The standard CMF's base project has the same clutter as the test copy's had.
  The script copes, but `tools/clean_template.py` could be run on it at
  release time (with the user's say-so).
- The Spanish in `TRANSLATIONS` and `SOURCE_NAMES` (and MA901's title and
  summary) was written by Claude: to be checked by a Spanish speaker. The
  user gave "Municipalidad" for Venezuela's admin 2; Claude used
  "Municipio" (the official term there): confirm with the user. MA801
  was added (Nov 2026) as the English twin of MA901 for testing.
- Venezuela's admin 1 and 2 data has no `_EN` name fields, so English maps
  label them from `ADM1_ES` (country language fallback). The test copy's
  `admn_ad1_py_all_reference.lyrx` had to be put back to the standard label
  (the live one labels P-codes only); it is a `LOCAL_CHANGES` file.
- Since the scale bar, legend columns and group background were added, only
  `landscape_a3` and (Mozambique, 24 Nov 2026) `portrait_a3` have been
  run. The scale bar's minimum width is measured on the page's long side
  (24 Nov 2026, user's request), so portrait bars match landscape ones.
- Layout items (Location map, legend ...) covering part of the Main map
  is accepted (user's decision, 24 Nov 2026): the user moves them in Pro
  after the run. README "Current state" says so; don't try to fix it.
- `fit_text_boxes` estimates text height from a character count
  (`CHAR_WIDTH_PER_SIZE` etc. in the script), erring on the large side
  (user's choice, 24 Nov 2026: a heuristic is fine). Venezuela's two-line
  list gets room for three. Only `data_sources` is in `FIT_TEXT_BOXES`;
  the disclaimer could be added if a longer one is cut off.
- MA803 (was MA806; Nov 2026): built for Venezuela only, on `landscape_a3`; test
  choices are USGS's shake map of the 7.5 earthquake (`..._mi75.shp`;
  the live MA007 used `..._micombined.shp`, field `max`, which the
  standard layer file doesn't colour) and the 7.5 epicentre (user's
  choice). The live MA007's hillshade is
  `211_elev/ven_elev_dem_ras_s1_gmted_pp_250m_utm19n_hlsdh.tif`, now
  moved to `211_elev/TempStoreJupyter/`, so its link is broken; not in the
  test copy (which has `ven_elev_hsh_ras_s1_gmted_pp_250m.tif`). Standard CMF, Dec 2026 (user's request, `6c51626` on
  `add-map-automation-notebook`): `evnt_shk_py_usgs.lyrx` and `.qlr`
  classify on `PARAMVALUE` (were `gridcode`) and point at
  `../../../../2_Active_Data/213_evnt/iso_evnt_shk_py_s3_usgs_pp_mi.shp`
  (were a 2023-tur-001 geodatabase feature class); text edits, Pro's
  formatting kept. Venezuela's `213_evnt` earthquake data (43 files)
  was added in Nov 2026 (in the Drive zip since 27 Dec 2026). Earthquakes and floods have
  an `EVENT_AREAS` entry and MA803 to MA806 (see "Floods" below). Its Location map is the national
  one (no event-area box beyond the layout's extent indicator). The shake
  is clipped to land (see "Views and disaster types"). The Spanish MMI class names in
  `TRANSLATIONS` were written by Claude. The standard CMF's
  `event_description.json` has no `hazard_category`, so the script stops
  until one is added (the test copies have Earthquake, Flood (added to
  Mozambique's, a `LOCAL_CHANGES` file; live has none) and Flash Flood).
- **Nice to have, later:** admin line casings (wide lower stroke) cover
  neighbouring segments' lines. Symbol layer drawing fixes that, but the
  user found (9 Dec 2026) that turning it on exceeds their PC's GPU limit,
  so the lines don't draw at all (same in Pro and in arcpy exports). Revisit
  when machines or Pro's rendering can cope; don't turn it on until then.
  What was tried: strokes given `primitiveName`s (`Line`, `Casing`) and the
  layer's `symbolLayerDrawing` listing them, top first; the edit script
  (rewrites Pro's JSON byte for byte) was a throwaway, easy to redo. Several
  standard `.lyrx` (`admn_ad0/adx_ln_*`, `ad2`/`ad3` ...) already have the
  setting on with names matching no stroke, which Pro ignores; leave them.
- Roads (10 Dec 2026, user's design; README "Layer file names"): the
  standard CMF's road styles are one `.lyrx` per source and class:
  `tran_rds_ln_osm_0mtw`, `_1prm`, `_2sec`, `_3trt`, `_4unc`, `_5res`,
  `_6trk`, `_7svc`, `_8foo` (footway, path, pedestrian, steps: "foo" is
  foot, not future), `_9oth` (catch-all, query `NOT IN` the others'
  values `OR fclass IS NULL`), and `tran_rds_ln_natearth_1prm`, `_2sec`;
  plus `tran_rrd_ln_osm` (rail, narrow_gauge). All old road styles were
  removed (`b4c26c8`, `7ea7666`; `ff825e4`'s split is superseded). Made by
  throwaway scripts from `tran_rds_ln_osm_web.lyrx` (rows 11-15 of the
  user's spreadsheet `Desktop/lyrx_summary/road_styles_standard_cmf.xlsx`)
  and `tran_rrd_ln_all.lyrx`, rewriting Pro's JSON byte for byte (floats
  kept as written). Symbols of `_5res` to `_9oth` were chosen by Claude.
  Checked in arcpy on Mozambique's full OSM roads (532,132): the ten
  classes draw each road once. Placeholder data paths
  (`2_Active_Data/232_tran/iso_tran_rds_ln_s0_osm_pp_roads.shp` etc.):
  arcpy can't relink a layer file without a data connection. QGIS
  `.qlr` twins not done (user: later). Copied to the three test copies.
  MA803 to MA806 have motorway, primary, secondary roads and railways (above the
  coastline); in all maps rivers are under lakes. Venezuela's test copy got the live OSM
  roads (`_osm_pp_primary`, `_secondary`) and rivers (`_s3_osm_pp`, 76 MB
  `.shp`) via the copy tool. The test
  railway file `ven_tran_rrd_ln_s3_osm_pp2.shp` also has subway, disused,
  abandoned and construction lines (`tran_rrd_ln_osm` leaves them out:
  378 of 817 drawn; construction is 659 km against 604 km of rail, e.g.
  all of Guárico's, the stalled Tinaco-Anaco and Encrucijada-Dos Caminos
  lines: left off by design, user agreed 10 Dec 2026) and its `pp2` isn't a permission code, so it is left
  out of the data sources.
- Small admin 1 polygons are labelled as a numbered list placed by Pro
  (from the `.lyrx` label settings); on MA901 it sits partly over Colombia.
- Population (10 Dec 2026, user's design): `popu_pop_ras_all.lyrx` in the
  standard CMF (`8a5c27b`), made by Claude from the standard DEM
  layer file's structure and the live MA006's classify colorizer (7
  classes: first transparent, cyan to blue to magenta; MA006's own
  limits were 1, 50, 250 ...). Placeholder data path
  `2_Active_Data/223_popu/iso_popu_pop_ras_s1_ghs_pp_100m.tif`. The
  script fits the limits (`fit_raster_classes`: 1-3-10 series, last class
  from the 99th percentile of cells > 0; upper bounds just below each
  limit, as Pro's are inclusive) and the heading shows the cell size.
  Read in blocks of rows (Venezuela's GHS raster is 13,411 x 14,236,
  F64). Checked on live rasters (read only): Venezuela WorldPop 1 km
  (30″, 0-3 ... 1,000-14,299), Nepal WorldPop 1 km (30″, 0-10 ...),
  Mozambique GHSL 1 km Mollweide (1 km), Nepal GHSL 100 m. Venezuela's
  test copy has `ven_popu_pop_ras_s1_ghs_pp_100m2025.tiff` (31 MB, a
  `.tiff`: `.tif` patterns find `.tiff` too) and its `.aux.xml`. Nepal's test copy
  has no population data (no event maps there); Mozambique's has GHSL 1 km
  (Dec 2026, for its flood maps).
  Spanish "Personas por píxel" is Claude's.
- Floods (27 Dec 2026, user's design): MA803 is in general "Disaster
  extent", titled per type ("Shake intensity", "Flood extent"); MA803 to
  MA806 for each type are made by `_event_maps` from `DISASTER_MAPS` in the
  config (the earthquake ones expand exactly as before). The flood layer
  `evnt_fld_py_all` (pattern `_evnt_fld_py_*.shp`) is a new standard CMF
  layer file, made by a throwaway script from the shake file's structure
  with the live Mozambique MA009's symbol (blue 0,77,168, no outline, 50%
  transparent, label "Flood extent", no field used; placeholder data path
  `2_Active_Data/213_evnt/iso_evnt_fld_py_s1_unosat_pp_fld-extent.shp`):
  committed in repo 3 as `257c4d4`; no `.qlr` twin. The user asked for a
  raster style at first, but MA009's data is polygons (live's only flood
  raster is CIMA's `moz_evnt_flo_ras_...`, "flo" not "fld"). Flood extents
  are scattered over the whole country, so the flood `EVENT_AREAS` entry is
  `automatic=False`: the run asks "How would you like to define the full
  extent of the affected area?" (1 automatic, only where automatic; 2 admin
  1 regions, listed by `ADM1_PCODE` with the % of each region the hazard covers
  (user's choice: not its share of the hazard): `choose_event_area_method`,
  `admin1_overlaps`, `admin1_extent`); `EVENT_AREA` in the config skips it.
  `event_area` clips with one `PairwiseClip` (the per-feature `intersect`
  took over 10 minutes on Mozambique's 58,490 flood polygons; now 6 s).
  Mozambique test copy: MA009's UNOSAT flood extent (20260123) and GHSL
  1 km population added to its file list. Its event view (1:3,400,000)
  uses Natural Earth and WFP railways by the testing rule; it has no roads
  data (OSM roads left out for size), so the event maps have no roads.
  Nepal's "Flash Flood" is a different type, with no event maps. The
  three example zips on Google Drive were remade and uploaded on 27 Dec
  2026, after these changes.
