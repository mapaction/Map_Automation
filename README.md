# MapAction map automation for ArcGIS Pro

A Python script, run with ArcGIS Pro's Python, that builds MapAction map
products automatically. No Python knowledge is needed to run it: it asks a
few questions, then does the rest. For each map it:

1. creates an ArcGIS Pro project (`.aprx`) from a template and the chosen
   layout (`.pagx`), using the CMF's default geodatabase and toolbox,
2. adds the layers for that map (styled by `.lyrx` layer files) and links each
   one to the right dataset in `2_Active_Data`; the feather layer, which
   fades everything outside the country, is made fresh from the country's
   boundary (see below),
3. sets the projections, label language and country filters (e.g. only the
   country's own ports), zooms the Main map to the country or to the area
   the disaster hit (see "Views and disaster types") and the Location map
   to the region, at tidy scales, and sizes the scale bar,
4. fills in the legend and the title, map number, GLIDE number, data sources,
   disclaimer and other text, in the map's language (see "Languages"), with
   white backgrounds behind the legend and
   text boxes (one shared, partly transparent background for the
   bottom-right marginalia group), and puts the donors' logos in place of
   the layout's donor logo placeholder,
5. saves the project and exports a JPEG,
6. tidies the project (removes clutter inherited from the template) and sets
   it to open with the Main map, Location map and layout as tabs, the maps at
   the same view as on the layout.

This repository is where it is developed and tested. It replaces the
Jupyter notebook `MapAction_Map_Automation_ArcPro_v29.ipynb`. (For a while
it was a notebook again, run inside ArcGIS Pro; that was dropped because
arcpy hangs there while building the maps. See "Running the script".)

## How this repository relates to the Crash Move Folders

Each MapAction disaster response (e.g. `2026-ven-001`) has its own **Crash
Move Folder (CMF)**: a folder with a fixed, standard structure. Three folders
are involved in this work:

1. **This repository** (`Documents/repos/Map_Automation`): where the script
   is developed and tested, against cut-down copies of real CMFs in
   `cmf_examples/`.
2. **The live Venezuela CMF** (`Nextcloud/Projects/2026/2026-ven-001`): used
   by MapAction for the response and synced to colleagues through Nextcloud.
   The Venezuela test copy's files came from it. It is **never edited** from
   here.
3. **The standard CMF** (`Documents/repos/default-crash-move-folder`, the
   `mapaction/default-crash-move-folder` repository): the empty CMF that every
   new response starts from. It is not touched during development.

When the script is ready, it will be copied from this repository into the
standard CMF (3), so every future response has it. This is a plain copy,
not a git link between the repositories. Because of this, the script must
only rely on the standard CMF structure, never on anything specific to this
repository or to Venezuela.

## What is in this repository

```
map_automation_pro.py          the script users run
map_automation_pro_config.py   settings: which maps, layers, testing mode...
run_map_automation.bat         double-click to run the script
README.md, CLAUDE.md           this guide, and notes for Claude Code sessions
tools/                         zips an example project for Google Drive;
                               refreshes the test data from the live project;
                               tidies the test copy's map template
cmf_examples/README.txt        download links and setup steps for the
                               example projects (not stored in git, see below)
```

## Setting up the example projects

The example projects are too large for git, so they are kept on MapAction's
Google Drive. Git ignores everything in `cmf_examples/` except
`README.txt`, which lists the download links and the setup steps:

1. download each zip and unzip it into `cmf_examples/`,
2. check the folder structure (e.g. `cmf_examples/2026-ven-001/event_description.json`),
3. create the symlinks.

Once unzipped, the Venezuela example looks like this:

```
cmf_examples/2026-ven-001/     test copy of the Venezuela project (see below)
  event_description.json       event details used by the script
  cmf_description.json         where the standard folders are
  TEST_ENVIRONMENT.txt         marks this as a test copy (allows testing mode)
  GIS/2_Active_Data/           the GIS data
  GIS/3_Mapping/               layer files, templates and layouts; the
                               script's outputs go in 33_ and 34_
  GIS/6_Pro_Default_Files/     empty default geodatabase and toolbox, copied
                               from the standard CMF; every new project uses them
  GIS/7_Python/map_automation/
                               links (symlinks) to the three script files
```

The script files are at the top of the repository, so the same script can
be tested against several example projects. Each example project gets
symlinks to them in `GIS/7_Python/map_automation/`, so it always
runs the current version. On Windows, creating symlinks needs **Developer
Mode** (Settings › System › For developers); create them with `mklink`
(the commands are in `cmf_examples/README.txt`).

**Updating an example on Google Drive.** After changing an example project
(e.g. a new data file, or a file in the table below), zip it with
`python tools/zip_example.py 2026-ven-001`. This leaves out the symlinks,
the script's outputs and clutter, and writes `../2026-ven-001.zip` next to
the repository. Upload it to Google Drive in place of the old one. If the
link changes, update `cmf_examples/README.txt`.

## The test environment and the live Venezuela project

The script relies on the standard CMF structure. To test safely,
`cmf_examples/2026-ven-001` is a **cut-down copy** of the live Venezuela CMF
(`Nextcloud/Projects/2026/2026-ven-001`) with the same folder structure. It
holds only the files the script uses: about 400 MB out of several tens of
GB.

The live project is synced to other users through Nextcloud. **Never edit it
from here, and never run the script in testing mode against it.** All
development and test runs happen in the copy.

The copy comes from Google Drive (see above). If you have the live project
in Nextcloud, you can also bring its data files up to date (or add a file
the script has started using) with:

```
python tools/copy_test_data.py 2026-ven-001            # copy missing files only
python tools/copy_test_data.py 2026-ven-001 --refresh  # also update files changed in the live project
```

This only reads from the live project. The list of files for each example
is in `tools/test_data/<project>.txt`; add any new file the script uses.
Then zip and re-upload the example (see above), so others get the change.

### More example projects: Mozambique and Nepal

`cmf_examples/2026-moz-001` and `cmf_examples/2026-npl-001` are made the same
way, from the live Mozambique and Nepal projects, to test how well the
script copes with other countries and with CMFs that were filled in
differently. They are copied as they are in live (except Venezuela's remade hillshade, Nepal's masked DEM and hillshade and split boundary lines: see "Files deliberately different"),
so the script may not run on them without changes. Their lists of files hold
the datasets the script's layers could match (any source, so several
candidates for most layers), the layer files, symbol sets, `06_source.csv`
and the donor logo, as for Venezuela (layer files aside: see below). Things to know:

- Mozambique's flood extent (`moz_evnt_fld_py_s0_UNOSAT_pp_fld-extent-20260123`,
  58,490 polygons, the live MA009's) and population (GHSL 1 km, Mollweide;
  WorldPop 100 m, 93 MB, left out for size) were added in Dec 2026 for its
  flood maps.
- Left out for size: Mozambique's SRTM DEM (2.2 GB) and SRTM hillshade
  (1.1 GB) and OSM roads (190 MB); Nepal's 30 m DEM (155 MB), OSM roads
  (395 MB; a 25 MB main-roads version is included), government rivers (270 MB) and lakes (95 MB), and the
  `..._govt_pp_affected` settlements (a copy of the settlements with extra
  columns). In their place, the test copies have a GMTED DEM for
  Mozambique and Natural Earth roads for Nepal, made for them (see below).
- Layer files come from the standard CMF, not live (see below). Live
  Mozambique's own have older descriptive names
  (`admin-adm1-line-reference.lyrx` ...), none of which the script uses.
- Mozambique's country language is Portuguese (`pt`), Nepal's English; both
  have English texts only and one donor (the German Federal Foreign Office).
- The data uses other suppliers than INE, and other naming: e.g. `INE` in
  capitals, `moz__tran_rds_ln...` (two underscores), `wrl_admn_ad0_...` for
  the world countries (`adx` elsewhere), Nepal's admin boundary lines all in
  one file (`npl_admn_ad_ln_...`) and its DEM from GMTED named `dtm`.

### Mozambique's DEM: made for the test copy

`2026-moz-001/GIS/2_Active_Data/211_elev/moz_elev_dem_ras_s0_gmted_pp_250m.tif`
is not in the live project, which only has a 2.2 GB SRTM 90 m DEM. It is
made like Venezuela's GMTED 250 m DEM: GMTED2010 mean elevation at 7.5 arc
seconds (USGS tile `30S030E_20101117_gmted_mea075.tif`, from
`edcintl.cr.usgs.gov/downloads/sciweb1/shared/topo/downloads/GMTED/Global_tiles_GMTED/075darcsec/mea/E030/`),
cut to Mozambique's bounding box and masked to its admin 0 polygon
(`moz_admn_ad0_py_s1_INE_pp.shp`) with GDAL, no resampling: outside the
country is nodata, as in Venezuela's. WGS 1984, Int16, LZW, 12.6 MB,
-5 to 2,394 m. The copy tool doesn't list it, so it is never overwritten
or removed. (Venezuela's own DEM has 6.25 arc second cells, so it was
resampled from GMTED's 7.5 at some point.)

### Nepal's roads: made for the test copy

`2026-npl-001/GIS/2_Active_Data/232_tran/npl_tran_rds_ln_s0_naturalearth_pp.shp`
is not in the live project, whose only road lines are a 395 MB OSM file.
It is made like Venezuela's Natural Earth roads: Natural Earth 10 m roads
(`ne_10m_roads`, version 5.0.0, from
`naciscdn.org/naturalearth/10m/cultural/ne_10m_roads.zip`), cut to Nepal's
admin 0 polygon (`npl_admn_ad0_py_s1_ocha_pp.shp`) with GDAL, keeping
Natural Earth's fields. 31 roads, `type` "Road" (9) or "Unknown" (22): no
"Major Highway", so both road styles draw them all as secondary roads.

Next to it, `npl_tran_rds_ln_s0_osm_pp_mainroads.shp` (25 MB) is the live
OSM roads file (`npl_tran_rds_ln_s0_osm_pp_roads.shp`, 395 MB, 580,197
roads) with only its main roads kept: `fclass` motorway, trunk, primary,
secondary or tertiary, and their links (17,967 roads, all fields): the
classes of the standard CMF's road layer files `tran_rds_ln_osm_0mtw` to
`_3trt`. No Nepal map uses roads yet (only Venezuela's MA803 to MA806 do).

The copy tool lists neither file, so they are never overwritten or
removed.

### Layer files: from the standard CMF

In every example, `312_Layer_files/3121_arcpro` is a copy of the standard
CMF's (`default-crash-move-folder/20YYiso3nn`), not of the live project's:
future responses start with the standard CMF's layer files, and its names
were made consistent in Nov 2026 (see "Layer file names"). The copy tool
makes the folder the same as the standard CMF's on every run (adding,
replacing and removing files), except Venezuela's two edited files below.
The live projects' own layer files are no longer used: live Venezuela's
still has e.g. `tran_air_pt_ourairports_lge-med.lyrx`, so the script no
longer runs there as it is.

### Files deliberately different from the live project

These are edited in the Venezuela test copy (and so in the Google Drive zip)
and are never overwritten by the copy tool (`LOCAL_CHANGES` in it):

| File | Change |
|---|---|
| `event_description.json` | `language_iso2` is `es` (the country language; the live file says `en`); disclaimer and donor credit translated to English; Spanish versions added (`default_disclaimer_text_ES`, `default_donor_credits_ES`, `donors_ES`); `donors` set to `["the United States"]` (the live file's list is empty, but its maps show the US flag). |
| `211_elev/ven_elev_hsh_ras_s1_gmted_pp_250m.tif` | Remade (Dec 2026, user's choice). Live's hillshade was made from the degree-based DEM without a degrees-to-metres scale, so slopes were exaggerated about 100,000 times (speckled, half black). The new one: the DEM averaged over 3 x 3 cells (about 580 m), GDAL multidirectional hillshade (scale 111120, z factor 2, edges computed), then put back on the DEM's grid (bilinear); Byte, 0 = no data, DEFLATE, overviews. Its `.aux.xml` is removed from the test copy and its file list. |
| `32_Map_Templates/321_arcpro/*.pagx`, `arcpro_templates_automation.aprx` | From the standard CMF (not live): its 2025 layouts, with room made for the disclaimer and QR caption, and an empty base project. The base project is also tidied with `tools/clean_template.py`: old tool and notebook history and broken connections (to the project the template was made in) removed; default geodatabase and toolbox set to `GIS/6_Pro_Default_Files`. The script also tidies every project it makes, whatever the template. |

In the Mozambique test copy (Dec 2026), `event_description.json` has `"hazard_category": "Flood"` added (the live file has none; its GLIDE number is a flood's). The script stops without a disaster type. Never overwritten by the copy tool.

`211_elev/moz_elev_hsh_ras_s0_gmted_pp_250m.tif` is remade too (27 Dec
2026, user's choice). Live's file is not a hillshade: it holds elevations
(-5 to 2,346 m, Int16, Web Mercator), so the hillshade style (0-180 stretch,
Multiply) drew it as a greyscale elevation ramp. The new one is made from the
test copy's GMTED DEM as Venezuela's: the DEM averaged over 3 x 3 cells
(about 700 m), GDAL multidirectional hillshade (scale 111120, z factor 2,
edges computed), back on the DEM's grid (bilinear); Byte, 0 = no data,
DEFLATE, overviews (11 to 237, mean 180). The scale is metres per degree at
the equator, as for Venezuela; at Mozambique's 10-27 S a degree of longitude
is 89-98% of that, so east-west slopes are slightly understated. Its live
sidecars (`.tfw`, `.ovr`, `.aux.xml`, `.clr`, `.xml`, `.lyrx`) are removed
from the test copy and its file list. The unused `..._250m_box.tif` stays as
in live.

In the Nepal test copy (Nov 2026), to simulate a better data scramble:

| File | Change |
|---|---|
| `211_elev/npl_elev_dem_ras_s0_srtm_pp_elevation90m.tif`, `npl_elev_hsh_ras_s0_srtm_pp_hillshade90m.tif` | Masked to Nepal's admin 0 polygon (`npl_admn_ad0_py_s1_ocha_pp.shp`) with GDAL, same grid, no resampling. The live files are already cut to Nepal but fill the rest of their rectangle with 0 and set no nodata, so the map drew a green 0 m rectangle around the country. Now 0 and everything outside the polygon is nodata (DEM -32768, 57 to 8,557 m: Everest's top cells fall just outside OCHA's polygon; hillshade 0), LZW. The DEM's `.aux.xml` (statistics of the old file) is removed from the test copy and its file list. |
| `202_admn/npl_admn_ad0_ln_s1_ocha_pp.shp` to `npl_admn_ad3_ln_s1_ocha_pp.shp` (new) | Live has all boundary lines in one file, `npl_admn_ad_ln_s1_ocha_pp.shp` (2,315 lines, field `adm_level` 0 to 3), which no layer pattern matches. Split by `adm_level` with GDAL into one file per level (151, 183, 603 and 1,378 lines), all fields kept. Each level holds only its own lines (admin 1 doesn't repeat the country border), as in Venezuela's files. The combined file stays, as in live. Not in the copy tool's file list, so never overwritten or removed. |

## Layer file names

The script finds each layer's style by its name in the config (e.g.
`tran_rrd_ln_all` → `tran_rrd_ln_all.lyrx` in
`31_Resources/312_Layer_files/3121_arcpro`), so the standard CMF must have
a layer file for each. Agreed in Nov 2026 (from the Venezuela response), and
done in the standard CMF:

- The theme part is the three-letter code from `03_theme.csv`: `por` (not
  `port`), `lak` (not `lake`), `shk`, `lnd`.
- `location`, not `inset`, for the Location map's layers.
- Airports: `lrg-med` (not `lge-med`).
- Separate files where sources have different attributes used in the
  styling: roads (see below) and lakes (`phys_lak_py_natearth`, one
  symbol; `phys_lak_py_osm`, which only draws features whose `fclass` is
  water, river or reservoir). The maps list a `LayerChoice` instead (see
  "Settings"), which offers both sources' files and uses the layer file of
  the one chosen.
- Roads (Dec 2026, user's design): one file per source and road class,
  numbered by rank, each with a definition query for its class (so other
  roads are neither drawn nor labelled), English labels, legend heading
  "Roads", layer name "<label> (<source>)", no scale range, and a
  placeholder data path in the CMF's own `2_Active_Data/232_tran` (the
  script relinks it; a layer file with no data connection can't be
  relinked). They replace every earlier road style. OSM (`fclass`):
  `tran_rds_ln_osm_0mtw` (Motorway: motorway, trunk and links), `_1prm`,
  `_2sec`, `_3trt` (with links), `_4unc` (unclassified, road, unknown:
  OSM's `highway=road` is `road` or, from Geofabrik, `unknown`), `_5res`,
  `_6trk` (track, track_grade1-5), `_7svc`, `_8foo` (footway, path,
  pedestrian, steps) and `_9oth` (everything else, including blank
  `fclass`: its query lists the other classes' values, so change it with
  them). Natural Earth (`type`): `tran_rds_ln_natearth_1prm` (Bypass,
  Major Highway, Secondary Highway) and `_2sec` (Beltway, Road, Unknown),
  with the OSM symbols. No QGIS (`.qlr`) twins yet.
- Railways have no styling attributes: `tran_rrd_ln_all` (the old OSM
  railway symbol, drawn for every feature, any source) and
  `tran_rrd_ln_osm` (the same symbol, OSM main-line track only: `fclass`
  rail or narrow_gauge; not light rail, subway, tram, disused ...).
- Small territories are not labelled (Nov 2026): the world admin 0 layers
  (`admn_adx_py_all_reference`, `admn_adx_py_all_location`) have the label
  rule `ROMNAM NOT IN ('Bird Island', 'Navassa Island', 'Bassas da India',
  'Juan de Nova Island', 'Europa Island')`. Add to this list in the standard CMF when a
  response finds another. Names, not ISO codes: Bird Island's code is
  `VEN` (it would hide "Venezuela"), Navassa's `UMI` and the French
  islands' `xFR` are shared with other territories.

## The feather (`carto_fea_py_all`)

The feather fades everything outside the affected country. The script makes
its data fresh, in the same way as tool "2.1 Create Feather" in MapAction's
Data Scramble toolbox (`GIS/6_Pro_Default_Files/MapAction_Data_Scramble_2023.atbx`
in the standard CMF): it erases the admin 0 polygon used for the maps from the
global background polygon
(`207_carto/wrl_carto_ext_py_s0_esri_pp_globalBackground.shp`). The result is
saved in `2_Active_Data/207_carto` with the toolbox's file name, e.g.
`ven_carto_fea_py_mapaction_pp_faded_country.shp`. It is reused if it is newer
than both inputs; in testing mode it is always remade.

The script also sets the feather's symbol itself, ignoring the layer file's.
The standard `carto_fea_py_all.lyrx` was made for older feather data (rings
around the country, each with an `xpar` transparency field), so it draws the
toolbox's single polygon as solid white. The script instead stacks 10 white
fills, each pulled 10 points further from the border, with opacities chosen
so the fade rises in equal steps: 10% at the border, 20% from 10 points out,
and so on, the outermost fill being fully white from 90 points out. The fade
is 100 points (about 35 mm) wide on the page, whatever the map's scale. The
numbers are `FEATHER_STEPS` and `FEATHER_STEP_PT` in the config. (Until Dec
2026 it was 21 fills at 15%, almost white after 200 points. Rings drawn as
lines were tried instead of stacked fills, but left holes.)

## Donor logos

The layouts have a donor logo placeholder (a picture of
`315_Logos/Placeholder/Placeholder_donor_logo.JPG`, reading "Replace with
donor logo"). The script replaces it with the logo of each donor in the
`donors` list of `event_description.json`, side by side, as large as fits
in the placeholder's box and aligned as the placeholder was (bottom right on
`landscape_a3`). Placeholders off the page are left alone.

Each donor's logo is found in `GIS/3_Mapping/31_Resources/315_Logos`:
the file or folder given in `DONOR_LOGOS` in the config, or else the folder
with the donor's name (ignoring case, punctuation and a leading "the"). From
a folder, the first `.png` is used, else `.jpg` and so on, RGB rather than
CMYK. If there are no donors, the placeholder is removed; if a donor's logo
can't be found, the placeholder stays on the map as a reminder and the
script says so before building.

## Data source names

The data sources text lists the source part of each dataset's file name
(e.g. `ourairports`), written out from the project's own list,
`2_Active_Data/200_data_name_lookup/06_source.csv` (e.g. "Our Airports").
Sources missing there come from `SOURCE_NAMES` in the config (e.g. `ine` →
`INE`); sources in neither are shown as they are, with a warning.

## Running the script

The script is in the project's `GIS/7_Python/map_automation/`
folder, with its settings file. ArcGIS Pro must be installed and signed in.

**The easy way:** double-click `run_map_automation.bat` in that folder (in
File Explorer). A window opens; answer the questions there, pressing Enter
after each one. The window stays open at the end so the results can be
read. The `.bat` finds ArcGIS Pro's Python itself (from the registry, or
`C:\Program Files\ArcGIS\Pro`) and says so if ArcGIS Pro isn't installed.

**From a Command Prompt:** go to that folder and run the script with ArcGIS
Pro's Python (`propy.bat`), e.g.:

```
cd /d C:\...\2026-ven-001\GIS\7_Python\map_automation
"C:\Program Files\ArcGIS\Pro\bin\Python\Scripts\propy.bat" map_automation_pro.py
```

(In PowerShell, put `&` before the quoted `propy.bat` path.) The script
finds the project it sits in. To build maps for another project, add
`--project <any folder inside that project>`.

It prints what it is doing as it goes, including a line before each stage
of each map, and lists the project and JPEG of each map at the end. ArcGIS
Pro can stay open, but close any of the script's earlier outputs in it.

**Don't run it inside ArcGIS Pro** (its Python window or a notebook).
There, arcpy hangs while it edits the new projects (it stopped at
removing the template's maps, with no error), so the script must run in a
separate Python, as above. This is also why it isn't a notebook any more.

For testing, pipe in the answers to its questions (PowerShell):

```
Set-Location cmf_examples\2026-ven-001\GIS\7_Python\map_automation
"2", "19N", "0", "2", "2" | & "C:\Program Files\ArcGIS\Pro\bin\Python\Scripts\propy.bat" map_automation_pro.py --test-datasets
```

`--test-datasets` (testing only) answers the "which dataset?" and "which
feature?" questions from `tools/test_data/preferred_datasets.json` in this
repository, which holds the choices for each example project. Leave it out
to be asked, as in a real response (`PREFERRED_DATASETS` and
`PREFERRED_FEATURES` in the config are empty). It only works in a project
with a `TEST_ENVIRONMENT.txt` file.

The questions, in order:

1. **Data** (only where it isn't clear): which dataset to use when several
   match a layer (for a `LayerChoice`, such as rivers from Natural Earth or
   OpenStreetMap, once per view: the national and event maps have different
   scales), and, for layers that show one feature of their data,
   which one (e.g. Venezuela's epicentre file holds two earthquakes,
   magnitude 7.5 and 7.2: choose one, or `0` for both). These come first,
   as the data chosen (e.g. the shake map) sets the area of the disaster
   maps, which the layout question needs.
2. **Area of the event maps** (only if the run has event maps): "How would
   you like to define the full extent of the affected area?" `1`:
   automatically from the hazard extent (only for disaster types whose
   `EVENT_AREAS` entry is automatic: so far earthquakes); `2`: by choosing
   the affected admin 1 regions. Choosing `2` lists the regions by P-code
   (`ADM1_PCODE`), each with how much of it the disaster covers (% of
   the region's area), then asks for their numbers
   or P-codes, separated by commas. `EVENT_AREA` in the config skips it.
3. **Main map projection:** ArcGIS Pro default (latitude/longitude, WGS
   1984), a UTM zone (e.g. `19N`; the project's Data Scramble Sheet lists
   it), or an EPSG/ESRI code.
4. **Location map projection:** the same options, plus `0` for "same as the
   Main map".
5. **Layout**, once for each view in the run (see "Views and disaster
   types"): one of the `.pagx` files in
   `GIS/3_Mapping/32_Map_Templates/321_arcpro`: the standard CMF's 2025
   layouts, `landscape_` or `portrait_` and `a0`, `a3` or `tabloid`.
   Choose a layout matching the shape of the area the maps show; the script
   says how wide it is compared with its height (the country for national
   maps, the disaster's area for event maps). The layouts' maps still hold
   layers from the project they were made in; the script removes them.

For the Venezuela test: `1` (automatic area), UTM `19N`, `0` (same as Main
map), `2` (`landscape_a3`) for MA801 and MA802, `2` again for MA803 to MA806.
For Mozambique (a flood): `2`, then the regions `MZ06, MZ05, MZ03, MZ09, MZ04, MZ02`,
UTM `36S`, `0`, `5` (`portrait_a3`) twice. A run with no event map (e.g.
Nepal, a flash flood, so MA803 to MA806 are left out) has no area question and
one layout question.

## Views and disaster types

Each map has a **view**, which sets the area its Main map shows
(`view` in its `MapSpec`):

- **national:** the whole affected country (MA801, MA802).
- **event:** the area the disaster hit (MA803 to MA806), worked out from the
  disaster's data. How depends on the disaster type (`EVENT_AREAS` in the
  config). For an **earthquake**: the shake map polygons with intensity 6
  or more (VI, Strong: the yellow area and above on the map), clipped to
  the country's admin 0 polygons (so shaking out at sea or across a border
  doesn't widen the map), plus a margin of 5% of the area's larger side on
  every side. For a **flood** there is no automatic rule: detections
  (and false ones, and permanent water) are scattered over the whole
  country, so their extent is about the whole country. The user chooses
  the affected admin 1 regions instead (see "Running the script"), and the
  area is their extent plus the same margin. This choice is offered for
  earthquakes too. The area's data is found even for a map that doesn't
  show it (e.g. the shake map, for MA806's population).

The Location map shows the region in both.

The **disaster type** comes from `hazard_category` in
`event_description.json` (e.g. `Earthquake`), or `DISASTER_TYPE` in the
config. If neither gives one, the script stops at the start and says how to
add it (the standard CMF's `event_description.json` has no `hazard_category`). The same map differs by disaster type (a shake map for an
earthquake, a flood extent for a flood...), so a map code can have one
`MapSpec` per type (`disaster_type`). A map is built in the version for
the event's disaster type; a code with no version for it is left out, with
a note. MA803 to MA806 exist for earthquakes and floods. They are the same
for every type except for the disaster's own layers, so the config describes
each type once (`DISASTER_MAPS`: MA803's title, its main layer and the
layers it adds) and makes its four maps from that (`_event_maps`). MA803 is
in general "Disaster extent", titled for each type: "Shake intensity",
"Flood extent".

**Floods:** `evnt_fld_py_all` is the flood extent polygons from any source
(UNOSAT, Copernicus EMS, CIMA...: one blue symbol, 50% transparent, no field
used), a layer file added to the standard CMF (Dec 2026), made from the
style of the live Mozambique MA009. The flood MA803 is MA802 plus the flood
extent, the hillshade above it, roads and railways, and thematic admin
styles, as for an earthquake (without the epicentre); MA804 to MA806 replace
or remove the flood extent as the earthquake maps do the shake map.

**MA803, "Shake intensity"** (situation overview, earthquake; was MA806
"Macroseismic shakemap" until 10 Dec 2026): MA802
plus the shake intensity (`evnt_shk_py_usgs`, 50% transparent) and the
epicentre (`evnt_epi_pt_usgs`, labelled in the legend with its magnitude), with the hillshade (`elev_hsh_ras_all`) directly above the shake map, so its Multiply blending shades it. Its admin boundaries use the **thematic** style
(grey lines) rather than the **reference** style (purple admin 1 lines):
the reference style is for maps whose subject is the admin areas, the
thematic style for maps about something else. (The live project's MA007
shake map used the reference style.)

Three more earthquake maps are made from MA803 (`layers_from`), with the
epicentre, roads and railways:

- **MA804, "Affected area overview with {admin1} and topography":** the
  DEM in place of the shake map (under the hillshade). Thematic admin
  styles, as MA803.
- **MA805, "Affected area overview with {admin1} and {admin2}":** no shake
  map or hillshade; admin 2 lines and polygons added, and the admin
  boundaries in the reference style, as on MA802 (the admin areas are the
  subject).
- **MA806, "Population density":** the population raster
  (`popu_pop_ras_all`, people per cell, from `223_popu`) in place of the
  shake map, under the hillshade. Its classes are fitted to the data
  (`FIT_CLASS_LAYERS`): seven classes, 0 to the first limit then limits
  from the series 1, 3, 10, 30 ... (0.1, 0.3 below 1), the last class
  starting at the first limit at or above the 99th percentile of the
  populated cells and reaching the largest value (Venezuela's GHS 100 m:
  0, 1, 3, 10, 30, 100, 300, 14,241; 1 km data: 0, 10, 30 ... 3,000, max).
  Each class holds low <= value < high (the last also its high). The
  legend heading gives the cell size: "People per pixel (100 m × 100 m)",
  "(1 km × 1 km)", or for data in degrees "(30″ × 30″)". The layer file
  (standard CMF, Dec 2026) is loosely based on the live Venezuela MA006's:
  the first class transparent, then cyan to blue to magenta. Patterns
  ending `.tif` also find `.tiff` files (Venezuela's GHS raster is one).

The shake data must be in **USGS ShakeMap's format**: its intensity
polygons (`mi.shp`, saved as e.g. `ven_evnt_shk_py_s3_usgs_pp_mi75.shp`),
with the intensity in the field `PARAMVALUE`. The standard layer file
(`evnt_shk_py_usgs.lyrx`, and its QGIS twin `evnt_shk_py_usgs.qlr`)
classifies on that field and points at a shapefile in `213_evnt` (fixed in
the standard CMF in Dec 2026: they were made from a 2023 Türkiye shake map
in a file geodatabase, classified on `gridcode`). Data in another form,
such as the Venezuela response's combined shake map (field `max`), is not
coloured, and the script stops when working out the area, naming the
fields the data has.

USGS's shake map is a rectangle that covers the sea too. Once the shake
data is chosen, the script **clips a copy of it to the land**: the world
country polygons used for the neighbouring countries
(`admn_adx_py_all_reference`'s data). The copy is saved next to the original
with `_ocean_clipped` added to its name (e.g.
`ven_evnt_shk_py_s3_usgs_pp_mi75_ocean_clipped.shp`), and the map uses it.
An existing copy is reused if it is newer than both inputs (in testing mode
it is always remade), and files ending in `_ocean_clipped` are never
offered in the data question. Which layers are clipped, and to what, is set
by `CLIP_TO_LAND`, `LAND_LAYER` and `CLIPPED_SUFFIX` in the config. (The
live project's MA007 used the unclipped data, cut at Venezuela's border by
ArcGIS Pro's map clipping instead: Map Properties > Clip Layers.)

## Languages

Two languages are involved:

- **Map language:** the language of the map's audience, set per map
  (`language` in its `MapSpec` in the config, e.g. `"ES"`). If it is not set,
  the map is in English.
- **Country language:** `language_iso2` in `event_description.json`, the main
  language of the affected country.

The map language sets:

- **Marginalia.** Title and summary come from the `MapSpec`, so write them in
  the map language. Disclaimer, donor credit and donors (for the logos) come
  from `event_description.json`: `default_disclaimer_text`,
  `default_donor_credits` and `donors` for English, and the same names
  ending `_ES`, `_FR` ... for other languages. **If a map needs one that is
  missing, the script stops and lists the fields to add.** Legend labels,
  the "Elevation (m)" heading, "Produced by", the disaster type in the
  heading above the title (e.g. "Venezuela (Bolivarian Republic of):
  Earthquake", on every map when `event_description.json` has a
  `hazard_category`) and the layout's own fixed text
  on the page ("Data Sources", "Map created by") are translated with
  `TRANSLATIONS` in the config; anything without a translation stays English,
  with a warning before the maps are built. Admin boundaries in the legend
  are named from `ADMIN_LEVEL_NAMES` (per country, by language): English maps
  show "English (country language)", e.g. "State (Estado)"; other maps show
  the country language's name, e.g. "Estado". Data source names: English from
  the project's `06_source.csv` (else `SOURCE_NAMES`), other languages from
  `SOURCE_NAMES` (e.g. `un` is "UN" in English, "ONU" in Spanish). The
  off-page `language` element gets the language's own name (`English`,
  `Español`, from `LANGUAGE_NAMES`).
- **Admin names** (country name and labels): the `ADM0_xx`, `ADM1_xx`,
  `ADM2_xx` fields in the map language where the data has them, else in the
  country language, else `ADM0_NAME` ... (newer COD data, e.g. Mozambique's:
  names in the local language); with none of these, the script stops. So an
  English map of Venezuela has the country name from `ADM0_EN` but admin 1
  labels from `ADM1_ES` (there is no `ADM1_EN`), and an English map of
  Mozambique uses `ADM0_NAME` and `ADM1_NAME` (Portuguese).

Not translated: map name, the off-page metadata (product type, status,
themes, scale, date, time zone...), and labels of non-admin layers (towns,
neighbouring countries: these come from their own data fields).

The test runs MA801, MA802 and MA803 to MA806 in English. MA901 (MA801 in Spanish) needs
the `_ES` texts of the Venezuela test copy.

## Map scales, scale bar and legend

- **Scales:** each map frame is zoomed to the country (event maps' Main map:
  to the disaster's area), then its scale is multiplied (Location map: x2,
  to show the region) and **rounded up**, so the area is never clipped. The rounding step grows with the scale: about a
  twentieth of it, from the series 1, 2, 5, 10, 20, 50... (e.g. between
  1:100,000 and 1:1,000,000 the step is 5,000, 10,000, 20,000 or 50,000). A
  map is zoomed out by under 8%. The fitted and rounded scales are printed.
- **Scale bar:** one division of the smallest "nice" number of km (1-9,
  10-90, 100-900...) that makes it at least 5% of the page's long side (the width of a
  landscape page, so portrait gets the same bar). It keeps the
  layout's alignment; its text is twice the layout's size and reads `km`.
- **Legend:** one column on landscape layouts, two on portrait. Layer names
  and headings are hidden (layer names are config codes), except for layers
  given a heading in `LEGEND_HEADINGS`, e.g. "Elevation (m)" for the DEM.

Outputs appear in:

- `GIS/3_Mapping/33_Map_Projects/<map code>/` (the `.aprx` projects)
- `GIS/3_Mapping/34_Map_Products_MapAction/<map code>/<version>/` (the JPEGs)

Only the Python standard library and what comes with ArcGIS Pro's Python (`arcpy`, and Pillow to read logo sizes) are used, so
nothing needs installing.

## Settings

Everything you are likely to change is in `map_automation_pro_config.py`:

| Setting | What it does |
|---|---|
| `TEST_MODE` | `True` deletes all previous outputs of the script before each run. Only works where `TEST_ENVIRONMENT.txt` exists. Set to `False` for real use. |
| `MAPS_TO_RUN` | Map codes to build, e.g. `["MA901"]`. `None` builds all. |
| `MAIN_MAP_PROJECTION`, `LOCATION_MAP_PROJECTION`, `LAYOUT` | Answers to the start-up questions. `None` asks; e.g. `"UTM 19N"`, `"SAME"`, `"landscape_a3"` skip the question. `LAYOUT` can also be set per view, e.g. `{"national": "portrait_a3", "event": "landscape_a3"}`. |
| `DISASTER_TYPE` | The disaster type (e.g. `"earthquake"`). `None` reads `hazard_category` from `event_description.json`. |
| `VIEWS`, `EVENT_AREAS` | The views maps can have, and how the area of an event map is found for each disaster type (layer, which features, margin, whether it can be automatic). See "Views and disaster types". |
| `EVENT_AREA` | How the area of the event maps is found: `None` asks, `"auto"` uses `EVENT_AREAS`, a list of admin 1 P-codes uses those regions. |
| `DISASTER_MAPS` | What MA803 to MA806 show for each disaster type (MA803's title and output name, the disaster's main layer and added layers). |
| `PREFERRED_FEATURES` | For layers showing one feature of their data (e.g. one epicentre): the feature to show, as a query, instead of asking. |
| `LEGEND_LABELS`, `LEGEND_VISIBLE_CLASSES_ONLY` | Legend labels for layers whose layer file has none (e.g. the epicentre, with its magnitude); layers whose legend lists only the classes on the map (the shake intensity). |
| `LANGUAGE_NAMES`, `TRANSLATIONS` | Languages maps can be made in (with each one's own name), and translations of the fixed English text (legend labels, "Data Sources"...). See "Languages". |
| `ADMIN_LEVEL_NAMES` | What each country calls its admin levels (Venezuela: State / Estado, Municipality / Municipio, Parish / Parroquia), by language, for the admin boundaries in the legend. |
| `TEMPLATE_FILE` | Base project each map starts from. |
| `PRO_DEFAULT_FILES_FOLDER`, `DEFAULT_GEODATABASE`, `DEFAULT_TOOLBOX` | Default geodatabase and toolbox of each new project (the empty placeholders in `GIS/6_Pro_Default_Files`). |
| `CLIP_TO_LAND`, `LAND_LAYER`, `CLIPPED_SUFFIX` | Layers whose data is clipped to the land (the shake map), the layer whose data is the land, and the suffix of the clipped copy's file name. |
| `FEATHER_LAYER`, `FEATHER_BACKGROUND` | The feather layer, and the global background polygon its data is made from. |
| `FEATHER_STEPS`, `FEATHER_STEP_PT` | The feather's fade: how many stacked white fills, and how far apart (points on the page). |
| `PREFERRED_DATASETS` | Which dataset to use when several match a layer. Any other layer with several matches is asked about. For a `LayerChoice`, the file can be given per view: `{"national": ..., "event": ...}`. |
| `LAYER_CHOICES` | Layers that can come from several sources, each with its own layer file (Natural Earth or OpenStreetMap settlements, primary and secondary roads, rivers, lakes; railways from OSM or any source). A map lists the choice's name (e.g. `phys_riv_ln`); the files matching any of its layers' patterns are offered together, once per view, and the layer whose pattern the chosen file matches is used. A layer can be in several choices: motorways (`tran_rds_ln_0mtw`) are Natural Earth primary roads or OSM motorways, as Natural Earth's primary class includes motorways. If two choices on one map pick the same layer, only the upper one is kept. Natural Earth suits 1:10,000,000 and smaller scales, OpenStreetMap larger ones. |
| `COUNTRY_NAME` | Country name on every map. `None` reads it from the admin 0 data, in the map language. |
| `SOURCE_NAMES` | How data sources are written on the map, by language. English only where the project's `06_source.csv` lacks them (`naturalearth` → `Natural Earth`). |
| `LOGOS_SUBFOLDER`, `LOGO_PLACEHOLDER_IMAGE`, `LOGO_GAP_MM`, `DONOR_LOGOS` | Donor logos: where they are, the placeholder picture they replace, the space between them, and each donor's logo file or folder. |
| `FRAME_EXTENTS`, `SCALE_ROUNDING_FRACTION` | The layer each map frame is zoomed to and its scale multiplier; the size of the rounding step. |
| `SCALE_BAR_NAME`, `SCALE_BAR_MIN_WIDTH`, `SCALE_BAR_TEXT_SIZE_FACTOR`, `SCALE_BAR_UNIT_LABEL` | The scale bar: minimum width (fraction of the page's long side), text size and unit label. |
| `LEGEND_EXCLUDE`, `LEGEND_HEADINGS`, `LEGEND_COLUMNS_LANDSCAPE`, `LEGEND_COLUMNS_PORTRAIT` | Main map layers left out of the legend; headings shown for some layers; legend columns. |
| `GROUP_BACKGROUNDS` | Layout groups that share one white background (with its opacity) instead of one per text box. |
| `FIT_TEXT_BOXES` | Text boxes made taller (upwards) when their text needs more lines; the elements above them in their layout group move up. |
| `FIT_STRETCH_LAYERS` | Raster layers (the DEM) whose colour stretch and legend labels are fitted to the chosen data; the fitted layer file is saved next to the map's project. National maps fit the whole raster; event maps only the cells inside the event's area (e.g. Venezuela: -8 to 4,829 m on MA801, 0 to 2,710 m on MA804). |
| `LEGEND_WRAP_WIDTH_MM` | Legend labels and headings wrap at this width (55 mm); a wider heading breaks before its bracket ("People per pixel" / "(100 m × 100 m)"). Headings get the labels' font size. |
| `FIT_CLASS_LAYERS`, `CLASS_LIMIT_STEPS`, `CLASS_TOP_PERCENTILE` | Raster layers of counts (population) whose classes are fitted to the chosen data in the same way: limits from the 1-3-10 series, the last class starting at the 99th percentile of the cells above 0. See MA806 in "Views and disaster types". |
| `LAYERS`, `MAPS` | Every layer that can be used, and the map products made from them (each with its map language, view and, if only for one, disaster type). A `LayerSpec` can hide the affected country (`exclude_affected_country`), show only it (`only_affected_country`, a field with the lower-case ISO3 code), turn labels off (`labels=False`) or have the user choose one of its features (`choose_feature`, e.g. the epicentre). A map's `layers` list is its drawing order, top first; the feather is on top (the epicentre above it). A map can instead take another map's layers with `layers_from` and change them with `remove_layers`, `replace_layers` (swap one for another in its place) and `add_layers` (each new layer drawn directly above a named one), e.g. MA802 is MA801 without the DEM and hillshade. |

Event details (GLIDE number, time zone, country language, contact email,
disclaimer, donor credit and donors in each map language, JPEG resolution) come from the project's
`event_description.json`, not from the config.

## Current state

- **MA801** (English) and **MA901** (the same map in Spanish) build cleanly
  from the test data (about 60 seconds each). **MA802** (country overview
  with admin 1 boundaries: MA801 without the DEM and hillshade, so no
  topography in the legend) builds for Mozambique (Nov 2026).
- **MA803** (earthquake situation overview, "Shake intensity", event
  view; was MA806) builds for Venezuela (27 Nov 2026), on `landscape_a3`
  only, with USGS's shake map and epicentre of the magnitude 7.5
  earthquake. **MA804** (topography), **MA805** (admin 1 and 2) and
  **MA806** (population density) build for Venezuela too (10 Dec 2026).
  The flood versions of MA803 to MA806 build for Mozambique (27 Dec 2026,
  `portrait_a3`), with UNOSAT's flood extent of 23 Jan 2026 (the data of
  the live MA009) and six chosen provinces. Other disaster types have
  none of these yet. The Location map is the same as the national maps'.
- The script has only been run in the test copy so far. A run as a
  notebook inside ArcGIS Pro (in the live Venezuela project and the test
  copy) hung while building the first map, which is why it is a script
  again.
- The feather, default geodatabase and toolbox, project tidying and opening
  tabs are new; the tabs and tidying are checked with arcpy but not yet
  confirmed by opening the project in ArcGIS Pro.
- The feather is not yet added to the Location map.
- Nice to have, later: where admin boundary segments meet, one segment's
  wide casing can cover its neighbour's line. ArcGIS Pro's "symbol layer
  drawing" fixes this, but it currently needs more graphics power than a
  typical laptop has (the lines then don't draw at all), so it is left off.
  Worth revisiting when machines or Pro's rendering improve.
- Only `landscape_a3` (Venezuela, Nepal) and `portrait_a3` (Mozambique)
  have been tested since the scale bar, legend column and group background
  changes; the other layouts have not.
- **Map items may cover part of the country.** The layouts place the
  legend, Location map and other items in fixed positions, so they can cover
  part of the Main map (on Mozambique's portrait A3 map, the Location map
  covers Cabo Delgado). This is accepted: the user moves them in ArcGIS
  Pro after the script has run.
- Text boxes in `FIT_TEXT_BOXES` (the `data_sources` list) grow upwards
  when their text needs more lines, moving the elements above them in their
  layout group up. The space needed is a cautious estimate from a character
  count, so there may be a small gap below the text; move things in ArcGIS
  Pro if it matters.
- Venezuela's admin 1 and 2 data only has Spanish names (`ADM1_ES`), so the
  English map's admin labels are in Spanish (the country language).
- The Spanish translations in `TRANSLATIONS` and `SOURCE_NAMES` were written
  by Claude and need checking by a Spanish speaker.

## Contributors

Work by Darren Connaghan, Harry Matchette-Downes, and possibly others in the
unpublished ArcMap version.
