r"""MapAction map automation for ArcGIS Pro.

Builds map projects (.aprx) and JPEG exports from a template project, a
layout (.pagx), layer files (.lyrx) and the data in 2_Active_Data, using the
standard MapAction project folder structure.

Run it with ArcGIS Pro's Python, from the project's
GIS/7_Python/map_automation folder (ArcGIS Pro installed and
signed in):

    "C:\Program Files\ArcGIS\Pro\bin\Python\Scripts\propy.bat" map_automation_pro.py

It finds the project it sits in (or use --project FOLDER), asks a few
questions, and builds the maps. main() at the end runs the steps in turn
(start_run, find_data, set_languages, ask_questions, check_before_building,
clear_old_outputs, build_maps). Settings (which maps to run, testing mode,
layers, map definitions) are in map_automation_pro_config.py, next to this
file. Event details are read from event_description.json at the root of the
project folder.

Don't run it inside ArcGIS Pro (its Python window or a notebook): there,
arcpy hangs while editing the new projects.

Only the standard library, arcpy and Pillow (both part of ArcGIS Pro's Python) are used.
"""

import argparse
import csv
import gc
import json
import math
import os
import re
import shutil
import stat
import sys
import textwrap
import time
import uuid
import zipfile
from dataclasses import dataclass, replace
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

import arcpy


# Folder this file was run from. Symlinks are deliberately NOT resolved,
# so a link to this file inside a project folder finds that project.
SCRIPT_DIR = Path(__file__).absolute().parent

sys.path.insert(0, str(SCRIPT_DIR))
import map_automation_pro_config as cfg  # noqa: E402

TEST_MARKER = "TEST_ENVIRONMENT.txt"
MAIN = "Main map"
LOCATION = "Location map"


# =============================================================================
# Project folder and event details
# =============================================================================

def find_project_root(start):
    """Walk up from `start` to the project root: the first folder holding both
    event_description.json and a GIS folder (GIS itself holds a blank copy of
    event_description.json, which is skipped). Returns None if there is none."""
    for folder in (start, *start.parents):
        if (folder / "event_description.json").is_file() and (folder / "GIS").is_dir():
            return folder
    return None


@dataclass(frozen=True)
class ProjectPaths:
    root: Path
    active_data: Path
    layer_files: Path
    templates: Path
    map_projects: Path
    map_exports: Path
    pro_defaults: Path   # 6_Pro_Default_Files (default geodatabase and toolbox)
    data_naming: Path    # data_naming_convention.json in 200_data_name_lookup
    logos: Path          # 315_Logos

    @classmethod
    def from_root(cls, root):
        """Folder locations come from cmf_description.json (standard defaults if it is missing)."""
        cmf = {}
        cmf_file = root / "cmf_description.json"
        if cmf_file.is_file():
            cmf = json.loads(cmf_file.read_text(encoding="utf-8"))

        def folder(key, default):
            return root / cmf.get(key, default)

        layer_rendering = folder("layer_rendering", "GIS/3_Mapping/31_Resources/312_Layer_files")
        return cls(
            root=root,
            active_data=folder("active_data", "GIS/2_Active_Data"),
            layer_files=layer_rendering / cfg.LAYER_FILES_SUBFOLDER,
            templates=folder("map_templates", "GIS/3_Mapping/32_Map_Templates") / cfg.TEMPLATES_SUBFOLDER,
            map_projects=folder("map_projects", "GIS/3_Mapping/33_Map_Projects"),
            map_exports=folder("export_dir", "GIS/3_Mapping/34_Map_Products_MapAction"),
            pro_defaults=root / cfg.PRO_DEFAULT_FILES_FOLDER,
            data_naming=folder("data_nc_definition",
                               "GIS/2_Active_Data/200_data_name_lookup/data_naming_convention.json"),
            logos=layer_rendering.parent / cfg.LOGOS_SUBFOLDER,
        )

    def default_geodatabase(self):
        return self.pro_defaults / cfg.DEFAULT_GEODATABASE

    def default_toolbox(self):
        return self.pro_defaults / cfg.DEFAULT_TOOLBOX

    def source_lookup_file(self):
        """The data naming convention's list of data sources (06_source.csv),
        as named in data_naming_convention.json."""
        filename = "06_source.csv"
        try:
            clauses = json.loads(self.data_naming.read_text(encoding="utf-8-sig"))["clauses"]
            filename = next(c["filename"] for c in clauses if c.get("name") == "source")
        except (OSError, ValueError, KeyError, TypeError, StopIteration):
            pass
        return self.data_naming.parent / filename

    def data_scramble_sheet_url(self):
        """Link from the '... Data Scramble Sheet.url' shortcut in the project root, if any."""
        for shortcut in self.root.glob("*Data Scramble Sheet*.url"):
            match = re.search(r"^URL=(.+)$", shortcut.read_text(errors="ignore"), re.MULTILINE)
            if match:
                return match.group(1).strip()
        return None


# Fields of event_description.json written in the map language: as they are
# for English, with _ES, _FR ... added for other languages.
LANGUAGE_FIELDS = ("default_disclaimer_text", "default_donor_credits", "donors")


def disaster_type_name(text):
    """A disaster type as the config writes it: lower case, single spaces
    ('Flash  Flood' -> 'flash flood'). '' for none."""
    return " ".join((text or "").split()).lower()


@dataclass(frozen=True)
class Event:
    """The fields of event_description.json that the maps use."""
    operation_id: str
    iso3: str          # lower case, as used in data file names
    glide: str
    time_zone: str
    language: str      # country language (language_iso2), upper case as in field names (ADM1_EN)
    jpeg_dpi: int
    disaster_type: str  # lower case, e.g. "earthquake" (DISASTER_TYPE, else hazard_category); "" if unknown (start_run stops)
    data: dict         # the whole file, for the fields in each map language

    @classmethod
    def from_json(cls, path):
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls(
            operation_id=data.get("operation_id", ""),
            iso3=data["affected_country_iso3"].lower(),
            glide=data.get("glide_number", ""),
            time_zone=data.get("time_zone", ""),
            language=(data.get("language_iso2") or "").strip().upper(),
            jpeg_dpi=int(data.get("default_jpeg_res_dpi") or 300),
            disaster_type=disaster_type_name(cfg.DISASTER_TYPE or data.get("hazard_category")),
            data=data,
        )

    @staticmethod
    def field_name(field, language):
        return field if language == "EN" else f"{field}_{language}"

    def missing_fields(self, language):
        """Fields this language needs that event_description.json lacks."""
        return [self.field_name(f, language) for f in LANGUAGE_FIELDS
                if self.field_name(f, language) not in self.data]

    def disclaimer(self, language):
        return self.data.get(self.field_name("default_disclaimer_text", language)) or ""

    def donor_credits(self, language):
        return self.data.get(self.field_name("default_donor_credits", language)) or ""

    def donors(self, language):
        """Donor names, for their logos."""
        names = self.data.get(self.field_name("donors", language)) or []
        return tuple(d.strip() for d in names if d and d.strip())

    def producer(self, language):
        """The off-page map_producer text: 'Produced by MapAction', web
        address and email, one per line."""
        url = re.sub(r"^https?://", "", self.data.get("default_source_organisation_url", "")).rstrip("/")
        lines = [
            translate("Produced by", language) + " "
            + self.data.get("default_source_organisation", "MapAction"),
            url,
            self.data.get("deployment_primary_email", ""),
        ]
        return "\n".join(line for line in lines if line)


# =============================================================================
# Languages
# =============================================================================

def translate(text, language, missing=None):
    """Text in the map language, from TRANSLATIONS in the config. English
    text with no translation is returned as it is (and added to `missing`,
    a set, if given). Numbers ('5035') are left alone."""
    if language == "EN" or not text or not text.strip():
        return text
    translated = cfg.TRANSLATIONS.get(language, {}).get(text.strip())
    if translated is not None:
        return translated
    if missing is not None and re.search(r"[A-Za-z]", text):
        missing.add(text.strip())
    return text


def translate_phrases(text, language):
    """Replace the TRANSLATIONS phrases found in a longer text (e.g. 'Map
    created by' in 'Map created by MapAction (date)'), longest first."""
    phrases = cfg.TRANSLATIONS.get(language, {}) if language != "EN" else {}
    for phrase in sorted(phrases, key=len, reverse=True):
        text = re.sub(rf"(?<!\w){re.escape(phrase)}(?!\w)", lambda _: phrases[phrase], text)
    return text


def country_heading(country, event, language):
    """The heading above the map title: the country name, then the disaster
    type if the event has one, in the map language, e.g. 'Venezuela
    (Bolivarian Republic of): Earthquake'."""
    if not event.disaster_type:
        return country
    return f"{country}: {translate(event.disaster_type.capitalize(), language)}"


def map_language(map_spec):
    """The map language: the MapSpec's, else English."""
    return (map_spec.language or "EN").strip().upper()


ADMIN_LINE_LAYER = re.compile(r"^admn_ad([1-9])_ln_")


def admin_level_name(level, language, event):
    """Legend label for a country's admin level boundary (ADMIN_LEVEL_NAMES):
    on English maps 'State (Estado)' (English, then the country language),
    otherwise the country language's name ('Estado'). None if not listed."""
    names = cfg.ADMIN_LEVEL_NAMES.get(event.iso3, {}).get(str(level), {})
    local = names.get(event.language)
    if language == "EN":
        english = names.get("EN")
        if english and local and local != english:
            return f"{english} ({local})"
        return english or local
    return local or names.get(language)


ADMIN_TITLE_PLACEHOLDER = re.compile(r"\{admin([1-9])\}")


def map_title(map_spec, language, event):
    """The map's title with each {adminN} placeholder replaced by the
    country's plural name for that level in the map language
    (ADMIN_LEVEL_NAMES "plural", e.g. 'states'), else 'admin-N regions'
    (translated from TRANSLATIONS). Returns (title, levels with no name)."""
    unnamed = []

    def name(match):
        level = match.group(1)
        plural = cfg.ADMIN_LEVEL_NAMES.get(event.iso3, {}).get(level, {}).get("plural", {})
        if plural.get(language):
            return plural[language]
        unnamed.append(level)
        return translate(f"admin-{level} regions", language)

    return ADMIN_TITLE_PLACEHOLDER.sub(name, map_spec.title), unnamed


@dataclass(frozen=True)
class MapLanguage:
    """A map's language and what follows from it."""
    code: str             # e.g. "ES"
    label_fields: dict    # admin level ("0", "1", "2") -> name field, e.g. {"1": "ADM1_ES"}
    country: str          # country name shown on the map
    level_names: dict     # admin boundary layer name -> legend label, e.g. "State (Estado)"
    title: str            # the MapSpec's title with {adminN} filled in (map_title)


# =============================================================================
# Asking the user
# =============================================================================

def ask(prompt, config_name):
    """input() that explains what to do when nobody can answer (e.g. a
    scheduled or piped run)."""
    try:
        return input(prompt).strip().lstrip("﻿")  # piped input may start with a BOM
    except EOFError:
        raise SystemExit(f"\nNo answer possible here. Set {config_name} in "
                         "map_automation_pro_config.py to skip this question.")


def choose_number(prompt, lowest, highest, config_name):
    while True:
        answer = ask(prompt, config_name)
        if answer.isdigit() and lowest <= int(answer) <= highest:
            return int(answer)
        print(f"  Please enter a number from {lowest} to {highest}.")


# =============================================================================
# Projections
# =============================================================================

UTM_ZONE = re.compile(r"^(?:UTM)?\s*(\d{1,2})\s*([NS])$", re.IGNORECASE)


def parse_projection(text, main=None):
    """Turn 'WGS84', 'UTM 19N', 'EPSG:32619', 'ESRI:102033', '32619' or
    'SAME' into a SpatialReference. Raises ValueError if it can't."""
    text = text.strip().upper()
    if text == "SAME":
        if main is None:
            raise ValueError("'SAME' only applies to the Location map")
        return main
    if text in ("WGS84", "WGS 84", "DEFAULT"):
        wkid = 4326
    elif match := UTM_ZONE.match(text):
        zone, hemisphere = int(match.group(1)), match.group(2)
        if not 1 <= zone <= 60:
            raise ValueError(f"UTM zones run from 1 to 60, not {zone}")
        wkid = (32600 if hemisphere == "N" else 32700) + zone  # WGS 1984 UTM
    else:
        code = re.sub(r"^(EPSG|ESRI)\s*:\s*", "", text)
        if not code.isdigit():
            raise ValueError(f"'{text}' is not a UTM zone or an EPSG/ESRI code")
        wkid = int(code)
    try:
        return arcpy.SpatialReference(wkid)
    except RuntimeError:
        raise ValueError(f"{wkid} is not a known EPSG/ESRI code")


def ask_projection(frame_name, config_name, scramble_url, main=None):
    print(f"\nProjection for the {frame_name}:")
    if main is not None:
        print(f"  0: same as the Main map ({pretty_name(main)})")
    print("  1: ArcGIS Pro default (latitude/longitude, WGS 1984)")
    hint = f": {scramble_url}" if scramble_url else ""
    print(f"  2: UTM zone, e.g. 19N (not sure? check the Data Scramble Sheet{hint})")
    print("  3: EPSG or ESRI code, e.g. 32619")
    while True:
        choice = choose_number(f"Choose {0 if main else 1}-3: ", 0 if main else 1, 3, config_name)
        try:
            if choice == 0:
                return main
            if choice == 1:
                return parse_projection("WGS84")
            if choice == 2:
                return parse_projection("UTM " + ask("UTM zone (e.g. 19N): ", config_name))
            return parse_projection(ask("EPSG or ESRI code: ", config_name))
        except ValueError as error:
            print(f"  {error}. Please try again.")


def projection_setting(setting, frame_name, config_name, scramble_url, main=None):
    """Projection from the config if set there, otherwise ask."""
    if setting is None:
        return ask_projection(frame_name, config_name, scramble_url, main)
    try:
        return parse_projection(setting, main)
    except ValueError as error:
        raise SystemExit(f"{config_name} = {setting!r}: {error}")


def pretty_name(spatial_reference):
    return spatial_reference.name.replace("_", " ")


# =============================================================================
# Layouts (.pagx files)
# =============================================================================

PAGE_UNIT_NAMES = {1025: "mm", 1033: "cm", 109008: "in"}  # .pagx page unit WKIDs


def page_size(pagx):
    """(width, height, unit) of a .pagx layout's page, or None if unreadable."""
    try:
        page = json.loads(pagx.read_text(encoding="utf-8-sig"))["layoutDefinition"]["page"]
        unit = PAGE_UNIT_NAMES.get((page.get("units") or {}).get("uwkid"), "")
        return page["width"], page["height"], unit
    except (KeyError, ValueError, OSError):
        return None


def describe_layout(pagx):
    size = page_size(pagx)
    if not size:
        return pagx.stem
    width, height, unit = size
    shape = "landscape" if width > height else "portrait"
    return f"{pagx.stem}  ({shape}, {width:g} x {height:g} {unit})".replace(" )", ")")


def shape_hint(area, extent):
    """Sentence on how wide an area (e.g. 'the country') is compared with its
    height, in the Main map projection (extent)."""
    try:
        ratio = extent.width / extent.height
    except (AttributeError, ZeroDivisionError):
        return ""
    shape = "landscape" if ratio >= 1 else "portrait"
    return (f"In the Main map projection {area} is {ratio:.2f} times as wide as it is "
            f"tall, so a {shape} layout is likely to fit best.")


def country_extent(admin0, spatial_reference):
    """The country's extent in the Main map projection, or None."""
    try:
        return arcpy.Describe(str(admin0)).extent.projectAs(spatial_reference)
    except Exception:
        return None


VIEW_AREAS = {"national": "the whole country", "event": "the area the disaster hit"}


def choose_layout(paths, view, codes, hint):
    """The layout for the maps of one view (codes: their map codes)."""
    layouts = sorted(paths.templates.glob("*.pagx"))
    if not layouts:
        raise SystemExit(f"No .pagx layouts found in {paths.templates}")

    setting = cfg.LAYOUT.get(view) if isinstance(cfg.LAYOUT, dict) else cfg.LAYOUT
    if setting:
        chosen = paths.templates / f"{setting}.pagx"
        if not chosen.is_file():
            raise SystemExit(f"LAYOUT ({view}) = {setting!r}: {chosen.name} not found in {paths.templates}")
        return chosen

    print(f"\nLayout for {', '.join(codes)} ({view} view: {VIEW_AREAS.get(view, view)}), "
          "from the .pagx files in the templates folder.")
    print("Choose a layout that matches the shape (aspect ratio) of the area the map shows.")
    if hint:
        print(hint)
    for number, pagx in enumerate(layouts, 1):
        print(f"  {number}: {describe_layout(pagx)}")
    return layouts[choose_number(f"Choose 1-{len(layouts)}: ", 1, len(layouts), "LAYOUT") - 1]


# =============================================================================
# Finding the data for each layer
# =============================================================================

PERMISSION_CODES = {"hh", "hp", "mh", "mm", "mp", "pp"}  # see 200_data_name_lookup/07_permission.csv


def data_source_of(dataset):
    """Source part of a MapAction data file name: the part just before the
    permission code, e.g. 'ine' in ven_admn_ad0_py_s1_ine_pp_country.shp.
    (The scale part is sometimes left out, so the position varies.)"""
    parts = dataset.stem.lower().split("_")
    for index in range(4, len(parts)):
        if parts[index] in PERMISSION_CODES:
            return parts[index - 1]
    return ""


def find_candidates(spec, event, paths):
    """The data files matching a layer's pattern. A pattern ending in .tif
    also finds .tiff files (GeoTIFFs come with either)."""
    prefix = {"country": event.iso3, "world": cfg.WORLD_PREFIX, "region": "reg"}[spec.prefix]
    folder = paths.active_data / spec.folder
    patterns = [spec.pattern] + ([spec.pattern + "f"] if spec.pattern.lower().endswith(".tif") else [])
    return sorted({p for pattern in patterns for p in folder.glob(prefix + pattern)
                   if p.is_file() and not p.stem.lower().endswith(cfg.CLIPPED_SUFFIX.lower())})


def ask_user_to_choose(names, candidates, what="", notes=None):
    """Ask which dataset to use for the layers `names` (`what` describes
    them, if given; `notes`: a note after each candidate). Returns None
    (layers skipped) if no answer can be given."""
    print(f"\nSeveral datasets match {what or ', '.join(repr(n) for n in names)}:")
    for number, candidate in enumerate(candidates, 1):
        print(f"  {number}: {candidate.name}" + (f"  ({notes[number - 1]})" if notes else ""))
    print("  (add your choice to PREFERRED_DATASETS in the config to skip this question)")
    try:
        number = choose_number(f"Choose 1-{len(candidates)}: ", 1, len(candidates), "PREFERRED_DATASETS")
    except SystemExit:
        print(f"  * no answer possible here, skipping {', '.join(names)}")
        return None
    return candidates[number - 1]


def preferred_file(preferred_datasets, name, view=None):
    """The lower-case file name PREFERRED_DATASETS gives for the layer or
    LayerChoice `name` ('' if none). An entry can be a file name, or (for a
    LayerChoice, chosen per view) {view: file name}."""
    value = preferred_datasets.get(name) or ""
    if isinstance(value, dict):
        value = value.get(view) or ""
    return value.lower()


def choose_dataset(names, candidates, preferred_datasets, view=None, what="", notes=None):
    """Pick one dataset for the layers `names` (which use the same files):
    the only match, else the configured choice (preferred_datasets: layer
    name -> file name, for any of them), else ask."""
    if len(candidates) <= 1:
        return candidates[0] if candidates else None

    for name in names:
        preferred = preferred_file(preferred_datasets, name, view)
        if preferred:
            for candidate in candidates:
                if candidate.name.lower() == preferred:
                    return candidate
            print(f"  * PREFERRED_DATASETS entry for '{name}' ({preferred}) matches no dataset")

    return ask_user_to_choose(names, candidates, what, notes)


def resolve_datasets(specs, event, paths, preferred_datasets):
    """Return {LayerSpec: dataset Path} for every spec that has data. Layers
    using the same files (e.g. the reference and thematic styles of the
    admin 1 polygons) share one choice, so nobody is asked twice."""
    groups = {}
    for spec in specs:
        groups.setdefault((spec.prefix, spec.pattern, spec.folder), []).append(spec)
    resolved = {}
    for group in groups.values():
        names = list(dict.fromkeys(spec.layer for spec in group))
        dataset = choose_dataset(names, find_candidates(group[0], event, paths), preferred_datasets)
        if dataset is not None:
            resolved.update({spec: dataset for spec in group})
    return resolved


def layer_choices_used(maps):
    """{(LayerChoice, view): [map codes]} for the LayerChoices the maps list."""
    choices = {c.name: c for c in cfg.LAYER_CHOICES}
    used = {}
    for map_spec in maps:
        for name in map_spec.layers:
            if name in choices:
                used.setdefault((choices[name], map_spec.view), []).append(map_spec.code)
    return used


def resolve_layer_choices(maps, event, paths, preferred_datasets):
    """Choose the data, and so the layer, of each LayerChoice the maps use,
    once per view: the files matching any of its layers' patterns are
    offered together, and the layer whose pattern the chosen file matches is
    used. Returns ({(choice name, view): LayerSpec, its view set},
    {that LayerSpec: dataset})."""
    specs = {s.layer: s for s in cfg.LAYERS}
    chosen, resolved = {}, {}
    for (choice, view), codes in layer_choices_used(maps).items():
        styles = {}  # candidate -> the first of the choice's layers whose pattern matches it
        for name in choice.layers:
            for candidate in find_candidates(specs[name], event, paths):
                styles.setdefault(candidate, name)
        candidates = sorted(styles)
        what = f"'{choice.name}' on the {view} maps ({', '.join(codes)})"
        dataset = choose_dataset([choice.name], candidates, preferred_datasets, view, what,
                                 [f"styled with {styles[c]}" for c in candidates])
        if dataset is not None:
            spec = specs[styles[dataset]]._replace(view=view)
            if resolved.get(spec, dataset) != dataset:
                print(f"  * '{spec.layer}' was chosen twice on the {view} maps, with different "
                      f"files: using {dataset.name}, not {resolved[spec].name}")
            chosen[(choice.name, view)] = spec
            resolved[spec] = dataset
    return chosen, resolved


def apply_layer_choices(maps, chosen):
    """The maps with each LayerChoice name in their layers replaced by the
    layer chosen for their view, or left out if no data was found for it.
    If two choices give the same layer (e.g. Natural Earth primary roads for
    both motorways and primary roads), only the upper one is kept.
    Returns (maps, notes on the choices and layers left out)."""
    names = {c.name for c in cfg.LAYER_CHOICES}
    new_maps, notes = [], []
    for map_spec in maps:
        layers = []
        for name in map_spec.layers:
            if name not in names:
                layers.append(name)
            elif (name, map_spec.view) in chosen:
                layer = chosen[(name, map_spec.view)].layer
                if layer in layers:
                    notes.append(f"{map_spec.code}: '{name}' uses '{layer}', which is already on the "
                                 "map, so it is left out")
                else:
                    layers.append(layer)
            else:
                notes.append(f"{map_spec.code}: no data found for '{name}' (none of its layers' "
                             "patterns match a file), so it is left out")
        new_maps.append(map_spec._replace(layers=layers))
    return new_maps, notes


def admin0_dataset(resolved):
    """The affected country's admin 0 polygons, if one of the layers uses them."""
    for spec, dataset in resolved.items():
        if spec.layer.startswith("admn_ad0_py") and dataset.suffix.lower() == ".shp":
            return dataset
    return None


# =============================================================================
# Choosing one feature to show (e.g. one of several epicentres)
# =============================================================================

@dataclass(frozen=True)
class ChosenFeature:
    """The feature of a layer's data that the maps show."""
    where: str     # definition query showing only it
    values: dict   # its choose_feature fields (config names) -> values, for LEGEND_LABELS


def layer_file_query(layer_name, paths):
    """The definition query saved in a layer file ('' if none)."""
    try:
        definition = json.loads((paths.layer_files / (layer_name + cfg.LAYER_FILE_EXT))
                                .read_text(encoding="utf-8-sig"))["layerDefinitions"][0]
        return (definition.get("featureTable") or {}).get("definitionExpression") or ""
    except (OSError, ValueError, KeyError, IndexError):
        return ""


def field_names(dataset):
    """{lower-case field name: field name} of a dataset."""
    return {f.name.lower(): f.name for f in arcpy.ListFields(str(dataset))}


def feature_rows(spec, dataset, where):
    """[(object ID, {field: value})] of the dataset's features matching
    `where`, for the spec's choose_feature fields that the data has."""
    present = field_names(dataset)
    fields = [(name, present[name.lower()]) for name in spec.choose_feature if name.lower() in present]
    oid = arcpy.Describe(str(dataset)).OIDFieldName
    with arcpy.da.SearchCursor(str(dataset), [oid] + [f for _, f in fields], where or None) as cursor:
        return [(row[0], {name: value for (name, _), value in zip(fields, row[1:])}) for row in cursor]


def format_value(value):
    """A field value as text: 7.5, not 7.500000000000000."""
    return f"{value:g}" if isinstance(value, float) else str(value)


def choose_feature(spec, dataset, paths, preferred_features):
    """Which feature of a choose_feature layer's data to show: a ChosenFeature,
    or None for all of them. Only features passing the layer file's own
    definition query are offered (e.g. 'mag > 7' for epicentres)."""
    preset = preferred_features.get(spec.layer)
    if preset:
        try:
            rows = feature_rows(spec, dataset, preset)
        except RuntimeError as error:
            raise SystemExit(f"PREFERRED_FEATURES entry for '{spec.layer}' ({preset}) does not work "
                             f"on {dataset.name}: {error}")
        if len(rows) != 1:
            print(f"  * PREFERRED_FEATURES entry for '{spec.layer}' ({preset}) matches {len(rows)} "
                  f"features of {dataset.name}, not one")
        return ChosenFeature(preset, rows[0][1] if len(rows) == 1 else {})

    query = layer_file_query(spec.layer, paths)
    try:
        rows = feature_rows(spec, dataset, query)
    except RuntimeError:  # the layer file's query doesn't suit this data
        query = ""
        rows = feature_rows(spec, dataset, query)
    if len(rows) <= 1:
        return None
    first = spec.choose_feature[0]
    rows.sort(key=lambda row: (row[1].get(first) is not None, row[1].get(first)), reverse=True)

    filtered = f" (those with {query}, as in the layer file)" if query else ""
    print(f"\n{dataset.name} has {len(rows)} features{filtered}. Which should '{spec.layer}' show?")
    print("  0: all of them")
    for number, (_, values) in enumerate(rows, 1):
        print(f"  {number}: " + ", ".join(f"{name} {format_value(value)}" for name, value in values.items()))
    print("  (add your choice to PREFERRED_FEATURES in the config to skip this question)")
    try:
        number = choose_number(f"Choose 0-{len(rows)}: ", 0, len(rows), "PREFERRED_FEATURES")
    except SystemExit:
        print(f"  * no answer possible here, so '{spec.layer}' shows all of them")
        return None
    if number == 0:
        return None
    oid, values = rows[number - 1]
    oid_field = arcpy.AddFieldDelimiters(str(dataset), arcpy.Describe(str(dataset)).OIDFieldName)
    return ChosenFeature(f"{oid_field} = {oid}", values)


# =============================================================================
# The area an "event" view map shows
# =============================================================================

def event_area(disaster_type, resolved, spatial_reference):
    """The extent (in the Main map projection) an "event" view map shows:
    the EVENT_AREAS features of the disaster's data, clipped to the affected
    country (admin 0 polygons), with a margin on every side. Stops the run
    if it can't be worked out."""
    area = cfg.EVENT_AREAS[disaster_type]
    dataset = event_area_dataset(disaster_type, resolved)
    admin0 = admin0_dataset(resolved)
    if admin0 is None:
        raise SystemExit(f"No admin 0 polygons found for the country, so the area of the {disaster_type} "
                         "maps can't be clipped to it.")
    # One geoprocessing clip (spatial index) rather than a geometry operation
    # per feature: flood data can have tens of thousands of polygons.
    where = area.where
    clipped = "memory/event_area"
    selection = None
    try:
        selection = arcpy.management.MakeFeatureLayer(str(dataset), "event_area_selection", where or None)[0]
        with arcpy.EnvManager(overwriteOutput=True, outputMFlag="Disabled", outputZFlag="Disabled"):
            arcpy.analysis.PairwiseClip(selection, str(admin0), clipped)
        with arcpy.da.SearchCursor(clipped, ["SHAPE@"], spatial_reference=spatial_reference) as cursor:
            extents = [shape.extent for (shape,) in cursor if shape is not None and shape.area > 0]
    except Exception as error:
        fields = ", ".join(field_names(dataset).values())
        raise SystemExit(f"Could not select {where or 'the features'} in {dataset.name} and clip them to "
                         f"{admin0.name} ({error}), so the area of the {disaster_type} maps can't be "
                         f"worked out. Its fields are: {fields}. The layer file '{area.layer}' expects "
                         "the standard format; choose other data for it.")
    finally:
        for item in (selection, clipped):
            if item is not None and arcpy.Exists(item):
                arcpy.management.Delete(item)
    if not extents:
        raise SystemExit(f"No features of {dataset.name}{' with ' + where if where else ''} are inside "
                         f"{admin0.name}, so the area of the {disaster_type} maps can't be worked out.")
    xmin, ymin = min(e.XMin for e in extents), min(e.YMin for e in extents)
    xmax, ymax = max(e.XMax for e in extents), max(e.YMax for e in extents)
    margin = area.margin * max(xmax - xmin, ymax - ymin)
    print(f"  area of the {disaster_type} maps: {len(extents)} feature(s) of {dataset.name}"
          f"{' with ' + where if where else ''}, "
          f"clipped to {admin0.name}, plus {area.margin:.0%} on every side")
    return arcpy.Extent(xmin - margin, ymin - margin, xmax + margin, ymax + margin,
                        spatial_reference=spatial_reference)


def event_area_dataset(disaster_type, resolved):
    """The data of the disaster's EVENT_AREAS layer. Stops if there is none."""
    area = cfg.EVENT_AREAS[disaster_type]
    dataset = next((d for s, d in resolved.items() if s.layer == area.layer and s.frame == MAIN), None)
    if dataset is None:
        raise SystemExit(f"No data found for '{area.layer}', so the area of the {disaster_type} "
                         "maps can't be worked out. Add the data, or leave those maps out of MAPS_TO_RUN.")
    return dataset


# =============================================================================
# The area an "event" view map shows, from admin 1 regions the user chooses
# =============================================================================

@dataclass(frozen=True)
class Admin1Region:
    pcode: str
    name: str
    covered: float  # fraction of the region the disaster covers


def admin1_data(resolved):
    """(the admin 1 polygons, their P-code field). Stops if either is missing."""
    admin1 = next((d for s, d in resolved.items()
                   if s.layer.startswith("admn_ad1_py") and d.suffix.lower() == ".shp"), None)
    if admin1 is None:
        raise SystemExit("No admin 1 polygons found, so the affected admin 1 regions can't be listed.")
    pcode = field_names(admin1).get("adm1_pcode")
    if pcode is None:
        raise SystemExit(f"{admin1.name} has no ADM1_PCODE field, so its regions can't be listed. "
                         "Choose other admin 1 data.")
    return admin1, pcode


def admin1_overlaps(disaster_type, resolved, name_field):
    """[Admin1Region], by P-code, with how much each overlaps the disaster
    (the EVENT_AREAS features). Areas are geodesic."""
    area = cfg.EVENT_AREAS[disaster_type]
    dataset = event_area_dataset(disaster_type, resolved)
    admin1, pcode = admin1_data(resolved)
    name_field = field_names(admin1).get((name_field or "").lower(), pcode)
    names, region_km2, hazard_km2 = {}, {}, {}
    with arcpy.da.SearchCursor(str(admin1), [pcode, name_field, "SHAPE@"]) as cursor:
        for code, name, shape in cursor:
            if shape is not None:
                names[str(code)] = str(name)
                region_km2[str(code)] = region_km2.get(str(code), 0) + shape.getArea("GEODESIC", "SQUAREKILOMETERS")
    print(f"  working out how much of each admin 1 region the {disaster_type} covers...", flush=True)
    overlap, selection = "memory/event_overlap", None
    try:
        selection = arcpy.management.MakeFeatureLayer(str(dataset), "event_overlap_selection",
                                                      area.where or None)[0]
        with arcpy.EnvManager(overwriteOutput=True, outputMFlag="Disabled", outputZFlag="Disabled"):
            arcpy.analysis.PairwiseIntersect([selection, str(admin1)], overlap)
        with arcpy.da.SearchCursor(overlap, [pcode, "SHAPE@"]) as cursor:
            for code, shape in cursor:
                if shape is not None:
                    hazard_km2[str(code)] = (hazard_km2.get(str(code), 0)
                                             + shape.getArea("GEODESIC", "SQUAREKILOMETERS"))
    except Exception as error:
        raise SystemExit(f"Could not overlay {dataset.name} on {admin1.name} ({error}).")
    finally:
        for item in (selection, overlap):
            if item is not None and arcpy.Exists(item):
                arcpy.management.Delete(item)
    return [Admin1Region(code, names[code],
                         min(hazard_km2.get(code, 0) / region_km2[code], 1) if region_km2[code] else 0)
            for code in sorted(names)]


def percent(fraction):
    """0.0004 -> '<0.1%', 0.123 -> '12.3%'."""
    if 0 < fraction < 0.0005:
        return "<0.1%"
    return f"{fraction:.1%}"


def ask_admin1_regions(regions, disaster_type):
    """The P-codes of the regions the user says are affected."""
    width = max(len(r.name) for r in regions)
    print(f"\nAdmin 1 regions, with how much of each the {disaster_type} covers:")
    print(f"       {'P-code':8} {'Name':{width}}  {'Covered':>8}")
    for number, r in enumerate(regions, 1):
        print(f"  {number:3}: {r.pcode:8} {r.name:{width}}  {percent(r.covered):>8}")
    by_code = {r.pcode.upper(): r.pcode for r in regions}
    while True:
        answer = ask("Enter the numbers or P-codes of the affected regions, separated by commas "
                     f"(e.g. 1, 3 or {regions[0].pcode}, {regions[-1].pcode}): ", "EVENT_AREA")
        chosen, wrong = [], []
        for item in filter(None, (part.strip() for part in answer.replace(";", ",").split(","))):
            if item.isdigit() and 1 <= int(item) <= len(regions):
                chosen.append(regions[int(item) - 1].pcode)
            elif item.upper() in by_code:
                chosen.append(by_code[item.upper()])
            else:
                wrong.append(item)
        if wrong:
            print(f"  Not in the list: {', '.join(wrong)}. Please try again.")
        elif not chosen:
            print("  Please enter at least one region.")
        else:
            return list(dict.fromkeys(chosen))


def automatic_types():
    """The disaster types whose area can be worked out automatically."""
    return [t for t, a in cfg.EVENT_AREAS.items() if a.automatic]


def choose_event_area_method(run, resolved, languages):
    """How the full extent of the affected area is found: "auto", or the list
    of affected admin 1 P-codes. From EVENT_AREA in the config, else asked."""
    disaster_type = run.event.disaster_type
    area = cfg.EVENT_AREAS[disaster_type]
    codes = [m.code for m in run.maps if m.view == "event"]
    event_map = next(m for m in run.maps if m.view == "event")
    name_field = languages[event_map.code].label_fields.get("1")
    setting = cfg.EVENT_AREA
    if setting == "auto":
        if not area.automatic:
            raise SystemExit(f"EVENT_AREA = 'auto', but the area of a {disaster_type} can't be worked out "
                             "automatically yet. Set EVENT_AREA to a list of admin 1 P-codes, or None to choose.")
        return "auto"
    if setting:
        admin1, pcode = admin1_data(resolved)
        known = {str(code).upper(): str(code) for (code,) in arcpy.da.SearchCursor(str(admin1), [pcode])}
        wrong = [code for code in setting if str(code).upper() not in known]
        if wrong:
            raise SystemExit(f"EVENT_AREA: {', '.join(wrong)} not found in {admin1.name}. Its P-codes are: "
                             f"{', '.join(sorted(known.values()))}")
        return list(dict.fromkeys(known[str(code).upper()] for code in setting))

    automatic = automatic_types()
    only = f"only implemented for {', '.join(t + 's' for t in automatic) or 'no disaster type'} so far"
    print(f"\nHow would you like to define the full extent of the affected area (the area "
          f"{', '.join(codes)} show)?")
    print(f"  1: automatically from the hazard extent ({only})")
    print("  2: by specifying which admin 1 regions are affected")
    while True:
        choice = choose_number("Choose 1-2: ", 1, 2, "EVENT_AREA")
        if choice == 1 and not area.automatic:
            print(f"  Not available for a {disaster_type} yet. Please choose 2.")
            continue
        break
    if choice == 1:
        return "auto"
    return ask_admin1_regions(admin1_overlaps(disaster_type, resolved, name_field), disaster_type)


def admin1_extent(resolved, pcodes, spatial_reference, margin):
    """The extent (in the Main map projection) of the given admin 1 regions,
    with a margin (fraction of the larger side) on every side."""
    admin1, pcode = admin1_data(resolved)
    field = arcpy.AddFieldDelimiters(str(admin1), pcode)
    where = f"{field} IN ({', '.join(repr(code) for code in pcodes)})"
    with arcpy.da.SearchCursor(str(admin1), ["SHAPE@"], where, spatial_reference=spatial_reference) as cursor:
        extents = [shape.extent for (shape,) in cursor if shape is not None]
    if not extents:
        raise SystemExit(f"No polygons of {admin1.name} with {where}.")
    xmin, ymin = min(e.XMin for e in extents), min(e.YMin for e in extents)
    xmax, ymax = max(e.XMax for e in extents), max(e.YMax for e in extents)
    pad = margin * max(xmax - xmin, ymax - ymin)
    print(f"  area of the event maps: admin 1 regions {', '.join(pcodes)}, plus {margin:.0%} on every side")
    return arcpy.Extent(xmin - pad, ymin - pad, xmax + pad, ymax + pad, spatial_reference=spatial_reference)


# =============================================================================
# Clipping data to the land (e.g. the shake map, which covers the sea too)
# =============================================================================

def event_area_specs(run):
    """The LayerSpecs (Main map) of the EVENT_AREAS layer that sets the area
    of this run's "event" view maps, if no map in the run shows it (e.g. the
    shake map, for an earthquake map of population): its data is still
    needed."""
    area = cfg.EVENT_AREAS.get(run.event.disaster_type)
    if area is None or not any(m.view == "event" for m in run.maps):
        return []
    if any(s.layer == area.layer and s.frame == MAIN for s in run.specs):
        return []
    return [s for s in cfg.LAYERS if s.layer == area.layer and s.frame == MAIN]


def land_spec():
    """The LayerSpec whose data is the land (LAND_LAYER, Main map)."""
    return next(s for s in cfg.LAYERS if s.layer == cfg.LAND_LAYER and s.frame == MAIN)


def clip_to_land(dataset, land):
    """A copy of `dataset` clipped to the polygons of `land`, next to it with
    CLIPPED_SUFFIX added to its name. Returns the copy, or the dataset itself
    (with a warning) if it can't be made."""
    target = dataset.with_name(dataset.stem + cfg.CLIPPED_SUFFIX + dataset.suffix)
    newest_input = max(dataset.stat().st_mtime, land.stat().st_mtime)
    if not cfg.TEST_MODE and target.is_file() and target.stat().st_mtime >= newest_input:
        print(f"  using the land-clipped copy {target.name} (newer than {dataset.name} and {land.name})")
        return target
    try:
        extent = arcpy.Describe(str(dataset)).extent
        with arcpy.EnvManager(overwriteOutput=True, extent=extent,
                              outputMFlag="Disabled", outputZFlag="Disabled"):
            arcpy.analysis.PairwiseClip(str(dataset), str(land), str(target))
    except Exception as error:
        if target.is_file():
            print(f"  * could not remake {target.name} (in use?), using the existing file: {error}")
            return target
        print(f"  * could not clip {dataset.name} to the land, so the maps use it unclipped: {error}")
        return dataset
    print(f"  made {target.name}: {dataset.name} clipped to the land ({land.name})")
    return target


def clip_layers_to_land(resolved, land):
    """Replace the data of the CLIP_TO_LAND layers in `resolved` with copies
    clipped to the land (one copy per dataset)."""
    clipped = {}
    for spec, dataset in list(resolved.items()):
        if spec.layer in cfg.CLIP_TO_LAND:
            if land is None:
                print(f"  * no land polygons ('{cfg.LAND_LAYER}') found, so '{spec.layer}' is not clipped")
                return
            if dataset not in clipped:
                clipped[dataset] = clip_to_land(dataset, land)
            resolved[spec] = clipped[dataset]


# =============================================================================
# The feather (fade outside the affected country)
# =============================================================================

def feather_file(admin0, event, paths):
    """Feather file name, as made by the Data Scramble toolbox (2.1 Create
    Feather): the admin 0 file's ending after the permission code, e.g.
    ven_admn_ad0_py_s1_ine_pp_country.shp ->
    ven_carto_fea_py_mapaction_pp_faded_country.shp."""
    parts = admin0.stem.split("_")
    ending = "country"
    for index in range(4, len(parts) - 1):
        if parts[index].lower() in PERMISSION_CODES:
            ending = "_".join(parts[index + 1:])
            break
    folder = (paths.active_data / cfg.FEATHER_BACKGROUND).parent
    return folder / f"{event.iso3}_carto_fea_py_mapaction_pp_faded_{ending}.shp"


def make_feather(admin0, event, paths):
    """Make the feather data: the admin 0 polygon erased from the global
    background polygon. Returns the file, or None if it can't be made."""
    background = paths.active_data / cfg.FEATHER_BACKGROUND
    if admin0 is None:
        print("  * no admin 0 polygons in these maps, so no feather")
        return None
    if not background.is_file():
        print(f"  * no feather: global background not found ({background})")
        return None

    target = feather_file(admin0, event, paths)
    newest_input = max(admin0.stat().st_mtime, background.stat().st_mtime)
    if not cfg.TEST_MODE and target.is_file() and target.stat().st_mtime >= newest_input:
        return target
    try:
        with arcpy.EnvManager(overwriteOutput=True, outputMFlag="Disabled", outputZFlag="Disabled"):
            arcpy.analysis.Erase(str(background), str(admin0), str(target))
    except Exception as error:
        if target.is_file():
            print(f"  * could not remake {target.name} (in use?), using the existing file: {error}")
            return target
        print(f"  * could not make the feather {target.name}: {error}")
        return None
    print(f"  made the feather {target.name} from {admin0.name}")
    return target


def offset_effect(distance_pt):
    """CIM offset effect; a negative distance moves a polygon's edge inwards,
    which for the feather (the world with the country cut out) is away from
    the country's border."""
    offset = arcpy.cim.CreateCIMObjectFromClassName("CIMGeometricEffectOffset", "V3")
    offset.method = "Rounded"
    offset.option = "Accurate"
    offset.offset = distance_pt
    return offset


def feather_symbol():
    """Stacked white fills, one per FEATHER_STEPS, each pulled FEATHER_STEP_PT
    further from the country's border. Where they overlap they add up, and
    their opacities are chosen so the fade rises in equal steps, from
    1/FEATHER_STEPS at the border to fully white: fill n (from 0) is
    1/(FEATHER_STEPS - n) opaque, so the outermost is 100%. (Rings drawn as
    strokes, tried in Dec 2026, left holes.)"""
    steps = cfg.FEATHER_STEPS
    fills = []
    for step in range(steps):
        fill = solid_fill([255, 255, 255, 100 / (steps - step)])
        fill.effects = [offset_effect(-step * cfg.FEATHER_STEP_PT)]
        fills.append(fill)
    return polygon_symbol(fills)


def style_feather(layer):
    """Give the feather layer its symbol. The layer file's own symbol is
    replaced: the standard one expects older ring-shaped feather data with
    an 'xpar' transparency field, which the toolbox's feather does not have."""
    definition = layer.getDefinition("V3")
    renderer = arcpy.cim.CreateCIMObjectFromClassName("CIMSimpleRenderer", "V3")
    renderer.symbol = feather_symbol()
    renderer.label = "Feather"
    renderer.patch = "Default"
    definition.renderer = renderer
    layer.setDefinition(definition)


def source_lookup(paths):
    """{source code: name} from the project's 06_source.csv (Value and
    Description columns), or {} if it can't be read."""
    file = paths.source_lookup_file()
    try:
        with open(file, encoding="utf-8-sig", newline="") as handle:
            return {row["Value"].strip().lower(): row["Description"].strip()
                    for row in csv.DictReader(handle)
                    if (row.get("Value") or "").strip() and (row.get("Description") or "").strip()}
    except (OSError, KeyError, csv.Error, UnicodeDecodeError) as error:
        print(f"  * could not read the data source names in {file.name} ({error}); "
              "using SOURCE_NAMES from the config")
        return {}


def source_display_names(sources, language, paths):
    """Marginalia names for data sources ('ourairports' -> 'Our Airports'),
    in the map language. English: from the project's 06_source.csv, else
    SOURCE_NAMES in the config. Other languages: from SOURCE_NAMES, else in
    English."""
    csv_names = source_lookup(paths)
    names, missing = [], []
    for source in sources:
        configured = cfg.SOURCE_NAMES.get(source, {})
        english = csv_names.get(source) or configured.get("EN")
        name = english if language == "EN" else configured.get(language)
        if not name:
            missing.append(source)
            name = english or source
        names.append(name)
    if missing:
        where = "06_source.csv or SOURCE_NAMES" if language == "EN" else f"SOURCE_NAMES ({language})"
        print(f"  * no name for these data sources in {where}: {', '.join(sorted(missing))} "
              f"(shown {'as they are' if language == 'EN' else 'in English, or as they are'})")
    return sorted(names, key=str.lower)


# =============================================================================
# Checks before building anything
# =============================================================================

def map_key(map_spec):
    """What identifies a MapSpec: its code and disaster type (None: any)."""
    return map_spec.code, disaster_type_name(map_spec.disaster_type) or None


def map_label(map_spec):
    """'MA806' or, for a map made for one disaster type, 'MA806 (earthquake)'."""
    code, disaster_type = map_key(map_spec)
    return f"{code} ({disaster_type})" if disaster_type else code


def expand_layers(maps):
    """The MapSpecs with layers_from, remove_layers, replace_layers and
    add_layers turned into a full layers list. layers_from takes the map
    made for the same disaster type, else the one for every type. Returns
    (maps, problems)."""
    by_key = {}
    problems = []
    for map_spec in maps:
        if map_key(map_spec) in by_key:
            problems.append(f"{map_label(map_spec)}: defined twice in MAPS")
        by_key.setdefault(map_key(map_spec), map_spec)
    done = {}

    def layers_of(map_spec, chain):
        key, code = map_key(map_spec), map_label(map_spec)
        if key in done:
            return list(done[key])
        if code in chain:
            problems.append(f"{code}: layers_from goes round in a circle ({' -> '.join(chain + (code,))})")
            return []
        if map_spec.layers_from is None:
            if map_spec.remove_layers or map_spec.replace_layers or map_spec.add_layers:
                problems.append(f"{code}: remove_layers, replace_layers and add_layers need layers_from")
            if map_spec.layers is None:
                problems.append(f"{code}: give either layers or layers_from")
            layers = list(map_spec.layers or [])
        else:
            if map_spec.layers is not None:
                problems.append(f"{code}: give either layers or layers_from, not both")
            base = by_key.get((map_spec.layers_from, key[1])) or by_key.get((map_spec.layers_from, None))
            if base is None:
                problems.append(f"{code}: layers_from '{map_spec.layers_from}' is not defined in MAPS")
                layers = []
            else:
                layers = layers_of(base, chain + (code,))
            for name in map_spec.remove_layers or []:
                if name in layers:
                    layers.remove(name)
                elif base is not None:
                    problems.append(f"{code}: remove_layers: '{name}' is not in {base.code}'s layers")
            for old, new in (map_spec.replace_layers or {}).items():
                if old not in layers:
                    if base is not None:
                        problems.append(f"{code}: replace_layers: '{old}' is not in {base.code}'s layers")
                elif new in layers:
                    problems.append(f"{code}: replace_layers: '{new}' is already in the layers")
                else:
                    layers[layers.index(old)] = new
            for name, above in (map_spec.add_layers or {}).items():
                if name in layers:
                    problems.append(f"{code}: add_layers: '{name}' is already in the layers")
                elif above not in layers:
                    problems.append(f"{code}: add_layers: '{name}' should go above '{above}', "
                                    "which is not in the layers")
                else:
                    layers.insert(layers.index(above), name)
        done[key] = layers
        return list(layers)

    return [m._replace(layers=layers_of(m, ())) for m in maps], problems


def validate_config():
    """Problems in the config that would make layers silently go missing.
    Returns (every map with its full layers list, problems)."""
    all_maps, problems = expand_layers(cfg.MAPS)
    layers_by_frame = {}
    for spec in cfg.LAYERS:
        layers_by_frame.setdefault(spec.frame, set()).add(spec.layer)
    all_layers = set().union(*layers_by_frame.values())

    choice_names = set()
    for choice in cfg.LAYER_CHOICES:
        if choice.name in all_layers or choice.name in choice_names:
            problems.append(f"LAYER_CHOICES: '{choice.name}' is used twice (in LAYERS or LAYER_CHOICES)")
        choice_names.add(choice.name)
        if not choice.layers or isinstance(choice.layers, str):
            problems.append(f"LAYER_CHOICES: '{choice.name}' needs a tuple of layer names")
            continue
        for name in choice.layers:
            if name not in layers_by_frame.get(choice.frame, set()):
                problems.append(f"LAYER_CHOICES: '{choice.name}': '{name}' has no entry in LAYERS "
                                f"for '{choice.frame}'")
    all_layers |= choice_names

    for map_spec in all_maps:
        code = map_label(map_spec)
        if map_spec.language and map_spec.language.strip().upper() not in cfg.LANGUAGE_NAMES:
            problems.append(f"{code}: language '{map_spec.language}' is not in LANGUAGE_NAMES "
                            f"({', '.join(cfg.LANGUAGE_NAMES)})")
        for name in map_spec.layers:
            if name.lower().endswith((".lyrx", ".lyr")):
                problems.append(f"{code}: '{name}' must not include the file extension")
            elif name not in all_layers:
                problems.append(f"{code}: '{name}' has no entry in LAYERS")
        if map_spec.view not in cfg.VIEWS:
            problems.append(f"{code}: view '{map_spec.view}' is not in VIEWS ({', '.join(cfg.VIEWS)})")
        elif map_spec.view == "event":
            disaster_type = map_key(map_spec)[1]
            area = cfg.EVENT_AREAS.get(disaster_type)
            if disaster_type is None:
                problems.append(f"{code}: an 'event' view map needs a disaster_type")
            elif area is None:
                problems.append(f"{code}: no EVENT_AREAS entry for '{disaster_type}'")
            elif area.layer not in layers_by_frame.get(MAIN, set()):
                problems.append(f"{code}: its area comes from '{area.layer}' (EVENT_AREAS), which has "
                                "no entry in LAYERS for the Main map")

    if cfg.CLIP_TO_LAND and cfg.LAND_LAYER not in layers_by_frame.get(MAIN, set()):
        problems.append(f"LAND_LAYER: '{cfg.LAND_LAYER}' has no entry in LAYERS for the Main map")

    for frame, (layer, _) in cfg.FRAME_EXTENTS.items():
        if layer not in layers_by_frame.get(frame, set()):
            problems.append(f"FRAME_EXTENTS: '{layer}' has no entry in LAYERS for '{frame}'")

    codes = [m.code for m in all_maps]
    for code in cfg.MAPS_TO_RUN or []:
        if code not in codes:
            problems.append(f"MAPS_TO_RUN: '{code}' is not defined in MAPS")
    return all_maps, problems


def check_layer_files(specs, paths):
    missing = sorted({spec.layer for spec in specs
                      if not (paths.layer_files / (spec.layer + cfg.LAYER_FILE_EXT)).is_file()})
    return [f"layer file missing: {paths.layer_files / (name + cfg.LAYER_FILE_EXT)}" for name in missing]


def admin_label_fields(map_spec, resolved, language, event):
    """{admin level: name field} for a map's labels and country name: ADMn_xx
    in the map language where the admin polygons have it, else in the
    country language, else ADMn_NAME (newer COD data: names in the local
    language, which its LANG field gives). Returns (fields, problems): a
    problem for each level with none of these. Boundary lines are not
    labelled, so are skipped."""
    fields, problems = {}, []
    by_level = {}
    for spec, dataset in resolved.items():
        match = re.match(r"admn_ad([012])_py_", spec.layer)
        if match and spec.layer in map_spec.layers and dataset.suffix.lower() == ".shp":
            by_level.setdefault(match.group(1), set()).add(dataset)
    for level, datasets in sorted(by_level.items()):
        present = set.intersection(*({f.name.upper() for f in arcpy.ListFields(str(d))}
                                     for d in datasets))
        wanted = [f"ADM{level}_{code}" for code in dict.fromkeys((language, event.language, "NAME"))
                  if code]
        field = next((f for f in wanted if f in present), None)
        if field:
            fields[level] = field
        else:
            names = ", ".join(sorted(d.name for d in datasets))
            problems.append(f"{map_spec.code} (map language {language}): {names} has no "
                            f"{' or '.join(wanted)} field to label admin {level} names with "
                            f"(has: {', '.join(sorted(present))})")
    return fields, problems


def country_name(admin0, field, event):
    """Country name for the map: from the config, else from the admin 0
    data's name field in the map language (ADM0_xx)."""
    if cfg.COUNTRY_NAME:
        return cfg.COUNTRY_NAME
    if admin0 is not None and field:
        try:
            with arcpy.da.SearchCursor(str(admin0), [field]) as cursor:
                for (value,) in cursor:
                    if value and value.strip():
                        return value.strip()
        except RuntimeError:
            pass
    print(f"  * could not read the country name ({field or 'no ADM0 name field'}); using "
          f"'{event.iso3.upper()}'. Set COUNTRY_NAME in the config to override.")
    return event.iso3.upper()


def lyrx_legend_labels(layer_file):
    """The symbol labels a layer file shows in a legend (simple renderer
    label, unique value and class break labels), read from the .lyrx JSON."""
    try:
        definition = json.loads(layer_file.read_text(encoding="utf-8-sig"))["layerDefinitions"][0]
    except (OSError, ValueError, KeyError, IndexError):
        return []
    renderer = definition.get("renderer") or {}
    labels = [renderer.get("label")]
    labels += [c.get("label") for g in renderer.get("groups") or [] for c in g.get("classes") or []]
    labels += [b.get("label") for b in renderer.get("breaks") or []]
    return [label for label in labels if label]


def legend_layers(map_spec):
    """The map's layers that the legend lists."""
    main_layers = {s.layer for s in cfg.LAYERS if s.frame == MAIN}
    return [n for n in map_spec.layers if n in main_layers and n not in cfg.LEGEND_EXCLUDE]


def untranslated_text(map_spec, language, paths, event):
    """English legend labels and headings of a map with no translation in
    TRANSLATIONS for its language (a MapLanguage), and the event's disaster
    type (in the heading). Admin boundaries named from ADMIN_LEVEL_NAMES are
    skipped."""
    missing = set()
    for name in legend_layers(map_spec):
        if name in cfg.LEGEND_LABELS and name not in language.level_names:
            translate(cfg.LEGEND_LABELS[name], language.code, missing)
        elif name not in language.level_names:
            for label in lyrx_legend_labels(paths.layer_files / (name + cfg.LAYER_FILE_EXT)):
                translate(label, language.code, missing)
        if name in cfg.LEGEND_HEADINGS:
            translate(cfg.LEGEND_HEADINGS[name], language.code, missing)
    for phrase in ("Produced by",):
        translate(phrase, language.code, missing)
    if event.disaster_type:
        translate(event.disaster_type.capitalize(), language.code, missing)
    return sorted(missing)


# =============================================================================
# Testing mode
# =============================================================================

def clear_outputs(paths):
    """Delete every map-code output folder this script can produce."""
    if not (paths.root / TEST_MARKER).is_file():
        raise RuntimeError(
            f"TEST_MODE is on, but {paths.root} has no {TEST_MARKER} file. Testing mode deletes "
            "outputs, so it only runs in a test copy of a project. Set TEST_MODE = False to "
            "run on a live project.")
    for map_spec in cfg.MAPS:
        for base in (paths.map_projects, paths.map_exports):
            folder = base / map_spec.code
            if folder.exists():
                try:
                    shutil.rmtree(folder)
                except PermissionError as error:
                    raise SystemExit(f"\nCannot delete {error.filename}: it is open in another "
                                     "program (usually ArcGIS Pro). Close it and run again.")
                print(f"  deleted {folder.relative_to(paths.root)}")


# =============================================================================
# Working with layers
# =============================================================================

def add_layer(map_obj, layer_file, name):
    """Add the first layer of a .lyrx to the bottom of a map, renamed to the
    config name so it can be found again by name."""
    try:
        layer = arcpy.mp.LayerFile(str(layer_file)).listLayers()[0]
    except Exception as error:
        print(f"  * could not load {layer_file.name}: {error}")
        return None
    layer.name = name
    map_obj.addLayer(layer, "BOTTOM")
    # addLayer adds a copy; return the one now in the map.
    return map_obj.listLayers(name)[-1]


def point_layer_at(layer, dataset):
    """Repoint a layer at a shapefile or raster in a folder workspace (the
    layer file must point at the same kind of data). Warns if the layer is
    still broken afterwards."""
    if not layer.supports("DATASOURCE"):
        return
    current = layer.connectionProperties
    new = dict(current)
    new["connection_info"] = dict(current.get("connection_info", {}), database=str(dataset.parent))
    # Shapefiles are named without their extension; rasters keep it.
    new["dataset"] = dataset.stem if dataset.suffix.lower() == ".shp" else dataset.name
    try:
        layer.updateConnectionProperties(current, new)
    except Exception as error:
        print(f"  * could not link {layer.name} to {dataset.name}: {error}")
        return
    if layer.isBroken:
        print(f"  * could not link {layer.name} to {dataset.name}: the layer is still broken")


def set_label_language(layer, label_fields):
    """Rewrite ADMn_xx field names in a layer's label expressions to the
    map's (label_fields: {"1": "ADM1_ES", ...}, see admin_label_fields).
    Works for VBScript ([ADM1_EN]), Python (!ADM1_EN!) and Arcade
    ($feature.ADM1_EN) expressions. A field is only switched if the layer's
    data has it."""
    if not (layer.supports("ISFEATURELAYER") and layer.isFeatureLayer):
        return
    fields = {f.name.upper() for f in arcpy.ListFields(layer)}
    pattern = re.compile(r"\bADM([012])_[A-Za-z]{2}\b", re.IGNORECASE)

    def switch(match):
        wanted = label_fields.get(match.group(1))
        return wanted if wanted in fields else match.group(0)

    for label_class in layer.listLabelClasses():
        expression = label_class.expression or ""
        new_expression = pattern.sub(switch, expression)
        if new_expression != expression:
            label_class.expression = new_expression


def progress(text):
    """One line of progress while a map is built, shown at once (so a stall
    shows where it happened)."""
    print(f"  {text}...", flush=True)


def save_with_retry(aprx, attempts=5, delay=1.5):
    """Save, retrying while a sync client (e.g. Nextcloud) briefly locks the file."""
    for attempt in range(1, attempts + 1):
        try:
            aprx.save()
            return
        except OSError:
            if attempt == attempts:
                raise
            print(f"  * save failed (file locked?), retrying in {delay}s")
            time.sleep(delay)


# =============================================================================
# Layout styling
# =============================================================================

def solid_fill(rgba):
    """CIM solid fill symbol layer; rgba is [red, green, blue, opacity %]."""
    color = arcpy.cim.CreateCIMObjectFromClassName("CIMRGBColor", "V3")
    color.values = list(rgba)
    fill = arcpy.cim.CreateCIMObjectFromClassName("CIMSolidFill", "V3")
    fill.enable = True
    fill.color = color
    return fill


def polygon_symbol(symbol_layers):
    """CIM symbol reference for a polygon symbol made of these layers."""
    polygon = arcpy.cim.CreateCIMObjectFromClassName("CIMPolygonSymbol", "V3")
    polygon.symbolLayers = symbol_layers
    reference = arcpy.cim.CreateCIMObjectFromClassName("CIMSymbolReference", "V3")
    reference.symbol = polygon
    return reference


def white_fill(opacity=100):
    """CIM symbol reference for a plain white fill (opacity in percent)."""
    return polygon_symbol([solid_fill([255, 255, 255, opacity])])


def all_elements(elements):
    """Layout CIM elements, including those inside groups."""
    for element in elements:
        yield element
        if type(element).__name__ == "CIMGroupElement":
            yield from all_elements(element.elements)


def legend_label(name, language, features):
    """A LEGEND_LABELS label in the map language, with the {field} values of
    the feature chosen for the layer (features: layer name -> ChosenFeature).
    Without them, the brackets holding the {field} are left out."""
    text = translate(cfg.LEGEND_LABELS[name], language)
    chosen = features.get(name)
    values = chosen.values if chosen else {}
    text = re.sub(r"\{(\w+)\}", lambda m: format_value(values[m.group(1)]) if values.get(m.group(1))
                  is not None else m.group(0), text)
    text = re.sub(r"\s*\([^()]*\{\w+\}[^()]*\)", "", text)
    return re.sub(r"\{\w+\}", "", text).strip()


def legend_label_size(layout):
    """The font size (points) of the legend's labels in the layout, which
    style_layout gives the headings too."""
    for element in layout.getDefinition("V3").elements:
        if type(element).__name__ == "CIMLegend":
            for item in [element.defaultLegendItem] + list(element.items or []):
                symbol = getattr(getattr(item, "labelSymbol", None), "symbol", None)
                if symbol is not None and symbol.height:
                    return symbol.height
    return 10


def legend_heading(layer, language, size=10):
    """A LEGEND_HEADINGS heading in the map language, with {cell_size}
    filled in from the layer's raster (cell_size_text). If it is wider than
    LEGEND_WRAP_WIDTH_MM at `size` points (estimated), it breaks before its
    bracket ('People per pixel' / '(100 m × 100 m)'); the legend would
    otherwise wrap it at a word inside the brackets."""
    text = translate(cfg.LEGEND_HEADINGS[layer.name], language)
    if "{cell_size}" in text:
        try:
            cell = cell_size_text(layer.dataSource)
        except Exception as error:
            print(f"  * could not read the cell size of {layer.name}'s data ({error})")
            cell = ""
        text = text.replace("{cell_size}", cell).replace(" ()", "")
    width_mm = len(text) * size * MM_PER_POINT * CHAR_WIDTH_PER_SIZE
    if width_mm > cfg.LEGEND_WRAP_WIDTH_MM and " (" in text:
        text = text.replace(" (", "\n(", 1)
    return text


def fill_legend(layout, main_map, language, features):
    """List the Main map's layers in the layout's legend, in drawing order,
    except those in LEGEND_EXCLUDE, with their labels in the map language
    (a MapLanguage). Admin boundaries are labelled with the country's name
    for the level (ADMIN_LEVEL_NAMES); LEGEND_LABELS layers with their label
    there, filled in from the chosen feature (features: layer name ->
    ChosenFeature)."""
    legends = layout.listElements("LEGEND_ELEMENT")
    if not legends:
        print("  * this layout has no legend")
        return
    legend = legends[0]
    label_size = legend_label_size(layout)
    legend.syncNewLayer = False
    for item in list(legend.items):
        legend.removeItem(item)
    for layer in main_map.listLayers():
        if layer.name not in cfg.LEGEND_EXCLUDE and not layer.isGroupLayer:
            if layer.name in language.level_names:
                set_symbol_label(layer, language.level_names[layer.name])
            elif layer.name in cfg.LEGEND_LABELS:
                set_symbol_label(layer, legend_label(layer.name, language.code, features))
            else:
                translate_symbol_labels(layer, language.code)
            legend.addItem(layer, "BOTTOM")
            if layer.name in cfg.LEGEND_HEADINGS:
                set_legend_heading(layer, legend_heading(layer, language.code, label_size))
    for item in legend.items:
        if item.name in cfg.LEGEND_VISIBLE_CLASSES_ONLY:
            try:
                item.showVisibleFeatures = True
            except Exception as error:
                print(f"  * could not limit the legend of {item.name} to the classes on the map: {error}")


def set_symbol_label(layer, text):
    """Set the label a layer's symbol shows in the legend (every class's, if
    it has several)."""
    cim = layer.getDefinition("V3")
    renderer = getattr(cim, "renderer", None)
    if renderer is None:
        return
    if hasattr(renderer, "label"):
        renderer.label = text
    for group in getattr(renderer, "groups", None) or []:
        for value_class in group.classes or []:
            value_class.label = text
    layer.setDefinition(cim)


def translate_symbol_labels(layer, language):
    """Put a layer's symbol labels (what the legend shows) in the map
    language, from TRANSLATIONS. Labels with no translation stay as they are."""
    if language == "EN":
        return
    cim = layer.getDefinition("V3")
    renderer = getattr(cim, "renderer", None)  # rasters have a colorizer instead (numbers)
    if renderer is None:
        return
    if getattr(renderer, "label", None):
        renderer.label = translate(renderer.label, language)
    for group in getattr(renderer, "groups", None) or []:
        if getattr(group, "heading", None):
            group.heading = translate(group.heading, language)
        for value_class in group.classes or []:
            value_class.label = translate(value_class.label, language)
    for class_break in getattr(renderer, "breaks", None) or []:
        class_break.label = translate(class_break.label, language)
    layer.setDefinition(cim)


def set_legend_heading(layer, text):
    """Set the heading a layer shows in legends: the raster colorizer's
    heading, or the feature renderer's. style_layout makes it visible."""
    cim = layer.getDefinition("V3")
    target = getattr(cim, "colorizer", None) or getattr(cim, "renderer", None)
    if target is None or not hasattr(target, "heading"):
        print(f"  * cannot set the legend heading of {layer.name}")
        return
    target.heading = text
    layer.setDefinition(cim)


def style_layout(layout):
    """White backgrounds for the legend and every text box, except text in
    GROUP_BACKGROUNDS groups, which share one background for the group.
    Legend entries show the symbol labels only (layer names are config
    codes), the legend has LEGEND_COLUMNS_LANDSCAPE or _PORTRAIT columns,
    and its frame shrinks or grows to fit them."""
    definition = layout.getDefinition("V3")
    in_group = set()  # ids of elements inside a GROUP_BACKGROUNDS group
    # all_elements yields each group before its members.
    for element in all_elements(definition.elements):
        kind = type(element).__name__
        if kind == "CIMGroupElement" and element.name in cfg.GROUP_BACKGROUNDS:
            in_group.update(id(member) for member in all_elements(element.elements))
            if element.graphicFrame is None:
                element.graphicFrame = arcpy.cim.CreateCIMObjectFromClassName("CIMGraphicFrame", "V3")
            frame = element.graphicFrame
            frame.backgroundSymbol = white_fill(cfg.GROUP_BACKGROUNDS[element.name])
            frame.backgroundGapX = frame.backgroundGapY = 2
            continue
        is_text = (kind == "CIMGraphicElement"
                   and type(element.graphic).__name__ == "CIMParagraphTextGraphic")
        if is_text and id(element) in in_group:
            if element.graphic.frame is not None:
                element.graphic.frame.backgroundSymbol = None
            continue
        if kind == "CIMLegend":
            frame = element.graphicFrame
            element.fittingStrategy = "AdjustFrame"
            landscape = layout.pageWidth > layout.pageHeight
            element.columns = cfg.LEGEND_COLUMNS_LANDSCAPE if landscape else cfg.LEGEND_COLUMNS_PORTRAIT
            element.labelWidth = cfg.LEGEND_WRAP_WIDTH_MM / MM_PER_POINT  # points
            for item in element.items:
                item.showLayerName = False
                item.showHeading = item.name in cfg.LEGEND_HEADINGS
                if item.headingSymbol and item.labelSymbol:  # headings as large as the labels
                    item.headingSymbol.symbol.height = item.labelSymbol.symbol.height
            gap = 2
        elif is_text:
            if element.graphic.frame is None:
                element.graphic.frame = arcpy.cim.CreateCIMObjectFromClassName("CIMGraphicFrame", "V3")
            frame = element.graphic.frame
            gap = 1
        else:
            continue
        frame.backgroundSymbol = white_fill()
        frame.backgroundGapX = frame.backgroundGapY = gap
    layout.setDefinition(definition)


ISO_PAGE_SIZES = {(1189, 841): "A0", (841, 594): "A1", (594, 420): "A2",
                  (420, 297): "A3", (297, 210): "A4",
                  (432, 279): "Tabloid"}  # mm, long side first (tabloid: 17 x 11 in)


def scale_text(layout):
    """The Main map's scale as the off-page 'scale' element shows it, e.g.
    '1: 5,200,000 (At A3)'; the page size is left out if it isn't an ISO size."""
    frames = layout.listElements("MAPFRAME_ELEMENT", MAIN)
    if not frames:
        return ""
    text = f"1: {round(frames[0].camera.scale):,}"
    to_mm = MM_PER_PAGE_UNIT.get(layout.pageUnits)
    if to_mm:
        page = sorted((round(layout.pageWidth * to_mm), round(layout.pageHeight * to_mm)), reverse=True)
        size = ISO_PAGE_SIZES.get(tuple(page))
        if size:
            text += f" (At {size})"
    return text


def update_text(layout, map_spec, version, event, language, sources, main_projection, map_name, paths):
    """Fill in the layout's text elements, in the map language (a
    MapLanguage). The layout's own fixed text on the page (e.g. 'Data
    Sources') is translated from TRANSLATIONS. map_name is the project's file
    name without the extension, e.g. MA901-v01-country-overview-..."""
    code = language.code
    texts = {
        "title": language.title,
        "summary": map_spec.summary,
        "map_name": map_name,
        "scale": scale_text(layout),
        "map_no": f"{map_spec.code} {version}",
        "country": country_heading(language.country, event, code),
        "glide_no": event.glide,
        "time_zone": event.time_zone,
        "create_date_time": time.strftime("%d %b %Y / %H:%M"),
        "data_sources": ", ".join(source_display_names(sources, code, paths)),
        "map_producer": event.producer(code),
        "disclaimer": event.disclaimer(code),
        "donor_credit": event.donor_credits(code),
        "spatial_reference": pretty_name(main_projection),
        "language": cfg.LANGUAGE_NAMES[code],
    }
    for element in layout.listElements("TEXT_ELEMENT"):
        was_off_page = element_right_edge(element) <= 0
        if texts.get(element.name):
            element.text = texts[element.name]
            if was_off_page:
                keep_off_page(element)
        elif code != "EN" and on_page(element, layout):
            translated = translate_phrases(element.text, code)
            if translated != element.text:
                element.text = translated


def anchor_fraction(element):
    """How far across its own width an element's position (anchor) point
    is: 0 on the left, 0.5 in the middle, 1 on the right."""
    anchor = element.getDefinition("V3").anchor or ""
    return 0 if "Left" in anchor else 1 if "Right" in anchor else 0.5


def element_right_edge(element):
    return element.elementPositionX + (1 - anchor_fraction(element)) * element.elementWidth


def on_page(element, layout):
    """Whether an element is (at least partly) on the page, left to right.
    Off-page elements, on either side, are spares or metadata."""
    left = element.elementPositionX - anchor_fraction(element) * element.elementWidth
    return element_right_edge(element) > 0 and left < layout.pageWidth


# Text box fitting: a rough, cautious estimate of the space text needs.
# Roboto's average character is about half its size; these overestimate.
CHAR_WIDTH_PER_SIZE = 0.55   # average character width / font size
LINE_HEIGHT_PER_SIZE = 1.25  # line spacing / font size
FIT_SPARE_MM = 1             # spare space below the last line
MM_PER_POINT = 25.4 / 72


def vertical_fraction(element):
    """How far up its own height an element's position (anchor) point is:
    0 at the bottom, 0.5 in the middle, 1 at the top."""
    anchor = element.getDefinition("V3").anchor or ""
    return 0 if "Bottom" in anchor else 1 if "Top" in anchor else 0.5


def element_bottom(element):
    return element.elementPositionY - vertical_fraction(element) * element.elementHeight


def text_height_needed_mm(element, width_mm):
    """Estimated height (mm) of a paragraph text element's text when
    wrapped to width_mm, from its font size and a character count."""
    symbol = element.getDefinition("V3").graphic.symbol.symbol
    size_mm = symbol.height * MM_PER_POINT
    chars_per_line = max(1, int(width_mm / (size_mm * CHAR_WIDTH_PER_SIZE)))
    text = re.sub(r"<[^>]+>", "", element.text)  # formatting tags take no space
    lines = sum(len(textwrap.wrap(paragraph, chars_per_line)) or 1 for paragraph in text.split("\n"))
    line_mm = size_mm * LINE_HEIGHT_PER_SIZE + (symbol.lineGap or 0) * MM_PER_POINT
    return lines * line_mm + FIT_SPARE_MM


def fit_text_boxes(layout):
    """Make the FIT_TEXT_BOXES text elements tall enough for their text.
    A box only grows, upwards (its bottom stays put); the elements above it
    in its layout group move up by as much, so nothing overlaps."""
    unit_mm = MM_PER_PAGE_UNIT.get(layout.pageUnits, 1)
    groups = layout.listElements("GROUP_ELEMENT")
    for name in cfg.FIT_TEXT_BOXES:
        found = [e for e in layout.listElements("TEXT_ELEMENT", name) if on_page(e, layout)]
        if not found:
            continue
        box = found[0]
        try:
            needed = text_height_needed_mm(box, box.elementWidth * unit_mm) / unit_mm
            extra = needed - box.elementHeight
            if extra <= 0:
                continue
            bottom = element_bottom(box)
            top = bottom + box.elementHeight
            group = next((g for g in groups if name in {e.name for e in g.elements}), None)
            above = [e for e in (group.elements if group else [])
                     if e.name != name and on_page(e, layout) and element_bottom(e) >= top - 1]
            box.elementHeight = needed
            box.elementPositionY = bottom + vertical_fraction(box) * needed
            for element in above:
                element.elementPositionY += extra
            print(f"  made '{name}' {extra * unit_mm:.1f} mm taller for its text"
                  + (f", moving up {', '.join(e.name for e in above)}" if above else ""))
        except Exception as error:
            print(f"  * could not fit the text box '{name}': {error}")


def keep_off_page(element, margin_mm=2):
    """Move an off-page element (left of the page) further left if its new
    text has made it reach onto the page. These elements hold metadata for
    MapAction's map export tool and must not show on the map."""
    overlap = element_right_edge(element) + margin_mm
    if overlap > 0:
        element.elementPositionX -= overlap


# =============================================================================
# Donor logos
# =============================================================================

# Picture types ArcGIS Pro can show, best first (.eps, .svg, .pdf are skipped).
LOGO_PICTURE_RANK = {".png": 0, ".jpg": 1, ".jpeg": 1, ".gif": 2, ".bmp": 3, ".tif": 4, ".tiff": 4}


def name_key(text):
    """Donor or folder name for matching: lower case, letters and digits
    only, without a leading article ('the German Federal Foreign Office' ->
    'germanfederalforeignoffice', 'los Estados Unidos' -> 'estadosunidos')."""
    text = re.sub(r"^(?:(?:the|el|la|los|las|le|les)\s+|l')", "", text.strip(), flags=re.IGNORECASE)
    return re.sub(r"[^a-z0-9]", "", text.lower())


def best_picture(folder):
    """The logo picture to use from a folder: .png first, then .jpg ...,
    RGB rather than CMYK or grey, nearest the top of the folder."""
    def rank(picture):
        text = str(picture.relative_to(folder)).lower()
        return (LOGO_PICTURE_RANK[picture.suffix.lower()], "cmyk" in text or "grau" in text,
                len(picture.parts), text)
    pictures = [p for p in folder.rglob("*") if p.suffix.lower() in LOGO_PICTURE_RANK and p.is_file()]
    return min(pictures, key=rank, default=None)


def donor_logo(donor, paths):
    """Logo file of a donor (see DONOR_LOGOS in the config), or None."""
    configured = {name_key(name): target for name, target in cfg.DONOR_LOGOS.items()}
    target = configured.get(name_key(donor))
    if target:
        candidate = paths.logos / target
    elif paths.logos.is_dir():
        candidate = next((f for f in paths.logos.iterdir()
                          if f.is_dir() and name_key(f.name) == name_key(donor)), None)
    else:
        candidate = None
    if candidate is None:
        return None
    if candidate.is_dir():
        return best_picture(candidate)
    return candidate if candidate.is_file() else None


def picture_aspect(picture):
    """Width / height of a picture, or None if it can't be read."""
    try:
        from PIL import Image  # part of ArcGIS Pro's Python
        with Image.open(picture) as image:
            width, height = image.size
        return width / height
    except Exception:
        return None


def logo_placeholders(layout):
    """[(picture element, its group or None, CIM box dict, anchor)] for each
    donor logo placeholder on the page (pictures off the page are spares)."""
    group_of = {}
    for group in layout.listElements("GROUP_ELEMENT"):
        for member in group.elements:
            group_of.setdefault(member.name, group)
    found = []
    for picture in layout.listElements("PICTURE_ELEMENT"):
        if not Path(picture.sourceImage or "").stem.lower().startswith(cfg.LOGO_PLACEHOLDER_IMAGE.lower()):
            continue
        cim = picture.getDefinition("V3")
        box = cim.graphic.box
        box = box if isinstance(box, dict) else {k: getattr(box, k) for k in ("xmin", "ymin", "xmax", "ymax")}
        on_page = (box["xmax"] > 0 and box["ymax"] > 0
                   and box["xmin"] < layout.pageWidth and box["ymin"] < layout.pageHeight)
        if on_page:
            found.append((picture, group_of.get(picture.name), box, cim.anchor or ""))
    return found


def place_logos(aprx, container, box, anchor, logos, gap):
    """Put the logos side by side, as large as fits in the box, aligned
    within it as the placeholder was anchored (e.g. bottom right).
    logos: [(donor, picture file)]."""
    box_width, box_height = box["xmax"] - box["xmin"], box["ymax"] - box["ymin"]
    aspects = [picture_aspect(picture) or box_width / box_height / len(logos) for _, picture in logos]
    height = min(box_height, (box_width - gap * (len(logos) - 1)) / sum(aspects))
    row_width = height * sum(aspects) + gap * (len(logos) - 1)
    across = 0 if "Left" in anchor else 1 if "Right" in anchor else 0.5
    up = 0 if anchor.startswith("Bottom") else 1 if anchor.startswith("Top") else 0.5
    x = box["xmin"] + across * (box_width - row_width)
    y = box["ymin"] + up * (box_height - height)
    for (donor, picture), aspect in zip(logos, aspects):
        width = height * aspect
        corners = [(x, y), (x, y + height), (x + width, y + height), (x + width, y), (x, y)]
        shape = arcpy.Polygon(arcpy.Array([arcpy.Point(*corner) for corner in corners]))
        aprx.createPictureElement(container, shape, str(picture), f"Logo - {donor}", False)
        x += width + gap


def add_donor_logos(aprx, layout, donors, paths):
    """Replace the layout's donor logo placeholder with the logos of the
    donors (from event_description.json, in the map language). With no
    donors, the placeholder is removed; if a donor's logo can't be found, it
    is left as a reminder."""
    placeholders = logo_placeholders(layout)
    if not placeholders:
        if donors:
            print("  * this layout has no donor logo placeholder, so no donor logos")
        return
    logos = [(donor, donor_logo(donor, paths)) for donor in donors]
    missing = [donor for donor, picture in logos if picture is None]
    if missing:
        print(f"  * no logo found for {', '.join(missing)}: the donor logo placeholder is left "
              f"on the map. Add the logo to {paths.logos.name} or DONOR_LOGOS in the config.")
        return
    gap = cfg.LOGO_GAP_MM / MM_PER_PAGE_UNIT.get(layout.pageUnits, 1)
    for picture, group, box, anchor in placeholders:
        layout.deleteElement(picture)
        if logos:
            place_logos(aprx, group or layout, box, anchor, logos, gap)
    if logos:
        print(f"  donor logos: {', '.join(picture.name for _, picture in logos)}")
    else:
        print("  no donors in event_description.json, so the donor logo placeholder is removed")


# =============================================================================
# Building one map
# =============================================================================

@dataclass(frozen=True)
class RunChoices:
    """Everything decided once at the start and used for every map."""
    template: Path
    layouts: dict           # view ("national", "event") -> .pagx file
    main_projection: object  # arcpy.SpatialReference
    location_projection: object
    event_extent: object    # arcpy.Extent the "event" view maps show (None if none run)
    features: dict          # layer name -> ChosenFeature (see choose_features)


def next_version(paths, map_code):
    """Next free version, e.g. 'v03' if MA901-v02-... exists."""
    pattern = re.compile(rf"^{re.escape(map_code)}-v(\d+)-", re.IGNORECASE)
    versions = [int(m.group(1))
                for f in (paths.map_projects / map_code).rglob("*")
                if (m := pattern.match(f.name))]
    return f"v{max(versions, default=0) + 1:02d}"


def set_project_defaults(aprx, target, paths):
    """Home folder, default geodatabase and default toolbox. The template's
    own point at the project it was made in, so ArcGIS Pro would ask for them
    each time the new project is opened."""
    aprx.homeFolder = str(target.parent)
    for setting, path in (("defaultGeodatabase", paths.default_geodatabase()),
                          ("defaultToolbox", paths.default_toolbox())):
        if path.exists():
            setattr(aprx, setting, str(path))


def create_project(template, pagx, target, paths):
    """New project from the template, with the template's maps and layouts
    replaced by the chosen .pagx layout (which brings its own Main map and
    Location map). saveACopy gives the copy new internal IDs, so it stays
    independent of the template even if that is open in ArcGIS Pro."""
    target.parent.mkdir(parents=True, exist_ok=True)
    progress(f"copying the template {template.name}")
    template_project = arcpy.mp.ArcGISProject(str(template))
    template_project.saveACopy(str(target))
    del template_project
    target.chmod(stat.S_IWRITE | stat.S_IREAD)  # templates are often read-only

    progress("opening the copy and setting its default geodatabase and toolbox")
    aprx = arcpy.mp.ArcGISProject(str(target))
    set_project_defaults(aprx, target, paths)  # first, so nothing is written to the template's old folders
    progress("removing the template's maps and layouts")
    for layout in aprx.listLayouts():
        aprx.deleteItem(layout)
    for map_obj in aprx.listMaps():
        aprx.deleteItem(map_obj)
    progress(f"importing the layout {pagx.name}")
    aprx.importDocument(str(pagx))
    removed = clear_imported_layers(aprx)
    if removed:
        progress(f"removed {removed} layer(s) that came with the layout")
    progress("saving the project")
    save_with_retry(aprx)
    del aprx


def clear_imported_layers(aprx):
    """Remove the layers and tables a .pagx brings in its maps (the standard
    layouts keep those of the project they were made in), so each map shows
    only the layers the script adds. Returns how many were removed."""
    removed = 0
    for map_obj in aprx.listMaps():
        for layer in map_obj.listLayers():
            if "\\" not in layer.longName:  # top level; a group takes its members with it
                map_obj.removeLayer(layer)
                removed += 1
        for table in map_obj.listTables():
            map_obj.removeTable(table)
            removed += 1
    return removed


RASTER_SUFFIXES = {".tif", ".tiff", ".img", ".jp2", ".dem"}
STRETCH_HISTOGRAM_BINS = 256


def raster_window(raster, extent):
    """(lower left corner, columns, rows) of the raster's cells covering
    `extent` (an arcpy.Extent in any coordinate system), for
    RasterToNumPyArray. None if they don't overlap."""
    if extent.spatialReference is not None and raster.spatialReference is not None:
        extent = extent.projectAs(raster.spatialReference)
    full, width, height = raster.extent, raster.meanCellWidth, raster.meanCellHeight
    first_col = max(0, math.floor((extent.XMin - full.XMin) / width))
    last_col = min(raster.width, math.ceil((extent.XMax - full.XMin) / width))
    first_row = max(0, math.floor((full.YMax - extent.YMax) / height))
    last_row = min(raster.height, math.ceil((full.YMax - extent.YMin) / height))
    if last_col <= first_col or last_row <= first_row:
        return None
    corner = arcpy.Point(full.XMin + first_col * width, full.YMax - last_row * height)
    return corner, last_col - first_col, last_row - first_row


def raster_stretch_stats(dataset, extent=None):
    """Statistics of a raster's band 1, in the form a stretch colorizer
    stores them (CIM 'StatsHistogram'), ignoring NoData. With an extent
    (arcpy.Extent), only of the cells inside it."""
    import numpy  # ships with ArcGIS Pro
    raster = arcpy.Raster(str(dataset))
    if extent is None:
        values = arcpy.RasterToNumPyArray(raster)
    else:
        window = raster_window(raster, extent)
        if window is None:
            raise ValueError("the raster doesn't cover the map's area")
        values = arcpy.RasterToNumPyArray(raster, *window)
    if values.ndim == 3:
        values = values[0]
    if raster.noDataValue is not None:
        values = values[values != raster.noDataValue]
    values = values[numpy.isfinite(values)] if values.dtype.kind == "f" else values.ravel()
    if values.size == 0:
        raise ValueError("the raster has no values")
    low, high = float(values.min()), float(values.max())
    histogram, _ = numpy.histogram(values, bins=STRETCH_HISTOGRAM_BINS, range=(low, high))
    return {"type": "StatsHistogram", "min": low, "max": high,
            "mean": float(values.mean()), "stddev": float(values.std()),
            "limitMin": low, "limitMax": high,
            "histogram": [int(count) for count in histogram], "nsamples": int(values.size),
            "resolution": (high - low) / (STRETCH_HISTOGRAM_BINS - 1)}


def positive_raster_values(dataset, rows_per_block=1000):
    """The values above 0 of a raster's band 1 (NoData left out), read a
    block of rows at a time, as a population raster can be too big to read
    at once (most of its cells are 0 or NoData)."""
    import numpy  # ships with ArcGIS Pro
    raster = arcpy.Raster(str(dataset))
    extent, cell_height = raster.extent, raster.meanCellHeight
    parts = []
    for first in range(0, raster.height, rows_per_block):
        rows = min(rows_per_block, raster.height - first)
        corner = arcpy.Point(extent.XMin, extent.YMax - (first + rows) * cell_height)
        block = arcpy.RasterToNumPyArray(raster, corner, raster.width, rows)
        if block.ndim == 3:
            block = block[0]
        if raster.noDataValue is not None:
            block = block[block != raster.noDataValue]
        block = block[block > 0]
        parts.append(block[numpy.isfinite(block)] if block.dtype.kind == "f" else block)
    return numpy.concatenate(parts).astype("float64") if parts else numpy.array([])


def log_step(index):
    """The class limit series 1, 3, 10, 30, 100 ... by index (0 is 1; -1 is
    0.3, -2 is 0.1 ...), rounded so 0.3 is not 0.30000000000000004."""
    multiplier = cfg.CLASS_LIMIT_STEPS[index % len(cfg.CLASS_LIMIT_STEPS)]
    power = index // len(cfg.CLASS_LIMIT_STEPS)
    return round(multiplier * 10.0 ** power, max(0, -power))


def class_limits(values, classes):
    """Class limits for a raster of counts (values: its values above 0):
    0, then classes - 1 steps of the 1-3-10 series, the highest being the
    first at or above CLASS_TOP_PERCENTILE of the values (lowered if needed
    to stay below the largest value), then the largest value. Returns
    (limits, decimal places for the labels)."""
    import numpy  # ships with ArcGIS Pro
    largest = float(values.max())
    target = float(numpy.percentile(values, cfg.CLASS_TOP_PERCENTILE))
    top = 0
    while log_step(top) < target:
        top += 1
    while log_step(top - 1) >= target:
        top -= 1
    while log_step(top) >= largest:
        top -= 1
    steps = [log_step(index) for index in range(top - classes + 2, top + 1)]
    decimals = max(0, -math.floor(math.log10(steps[0])))
    return [0] + steps + [largest], decimals


def format_limit(value, decimals):
    """A class limit for a legend label, e.g. '1,000' or '0.3'."""
    return f"{value:,.{decimals}f}"


def fit_raster_classes(colorizer, dataset):
    """Fit a classify colorizer's limits and labels to a raster of counts
    (class_limits), keeping its colours. Each class holds low <= value <
    high, the last one also its high (the largest value): Pro puts a value
    equal to a class's upper bound in that class, so each upper bound but the
    last is set just below the limit. Returns the limits, for a message."""
    breaks = colorizer.get("classBreaks") or []
    if len(breaks) < 2:
        raise ValueError("the layer file's colorizer has fewer than 2 classes")
    values = positive_raster_values(dataset)
    if values.size == 0:
        raise ValueError("the raster has no values above 0")
    limits, decimals = class_limits(values, len(breaks))
    top = math.ceil(limits[-1] * 10 ** decimals) / 10 ** decimals
    for index, raster_class in enumerate(breaks):
        low, high = limits[index], limits[index + 1]
        last = index == len(breaks) - 1
        raster_class["upperBound"] = high if last else math.nextafter(high, -math.inf)
        raster_class["label"] = f"{format_limit(low, decimals)} - {format_limit(top if last else high, decimals)}"
    colorizer["classificationMethod"] = "Manual"
    return [format_limit(limit, decimals) for limit in limits[:-1]] + [format_limit(top, decimals)]


def cell_size_text(dataset):
    """A raster's cell size for a legend heading, e.g. '100 m × 100 m',
    '1.1 km × 1.1 km' or '30″ × 30″' (degrees, in arc-seconds)."""
    raster = arcpy.Raster(str(dataset))
    sizes = (raster.meanCellWidth, raster.meanCellHeight)
    reference = raster.spatialReference
    if reference is not None and reference.type == "Geographic":
        seconds = [size * 3600 for size in sizes]
        if min(seconds) >= 60:
            texts = [f"{round(s / 60, 1):g}′" for s in seconds]
        else:
            texts = [f"{round(s, 1):g}″" for s in seconds]
    else:
        unit = reference.linearUnitName.lower() if reference is not None else ""
        if unit not in ("meter", "metre", ""):
            texts = [f"{round(s, 1):g} {reference.linearUnitName}" for s in sizes]
        elif min(sizes) >= 1000:
            texts = [f"{round(s / 1000, 1):g} km" for s in sizes]
        else:
            texts = [f"{round(s, 1):g} m" for s in sizes]
    return f"{texts[0]} × {texts[1]}"


def adapted_layer_file(layer_file, dataset, folder, extent=None):
    """A copy of a raster layer file whose colours are fitted to this
    dataset's values. FIT_STRETCH_LAYERS (a stretch colorizer): its stored
    statistics, and its legend's lowest and highest labels (e.g. '-20' and
    '5035' in the standard elevation file, from another country), from the
    cells inside `extent` if given (an event map's area), else all of them.
    FIT_CLASS_LAYERS (a classify colorizer): its class limits and labels
    (fit_raster_classes). Written to folder; returns its path, or None (use
    the layer file as it is)."""
    if dataset.suffix.lower() not in RASTER_SUFFIXES:
        return None
    if layer_file.stem in cfg.FIT_CLASS_LAYERS:
        return adapted_classes_layer_file(layer_file, dataset, folder)
    if layer_file.stem not in cfg.FIT_STRETCH_LAYERS:
        return None
    try:
        definition = json.loads(layer_file.read_text(encoding="utf-8-sig"))
        colorizers = [layer["colorizer"] for layer in definition.get("layerDefinitions", [])
                      if (layer.get("colorizer") or {}).get("type") == "CIMRasterStretchColorizer"]
        if not colorizers:
            return None
        stats = raster_stretch_stats(dataset, extent)
        for colorizer in colorizers:
            colorizer["stretchStats"] = stats
            classes = colorizer.get("stretchClasses") or []
            if len(classes) >= 2:
                classes[0]["value"], classes[0]["label"] = stats["min"], f"{stats['min']:.0f}"
                classes[-1]["value"], classes[-1]["label"] = stats["max"], f"{stats['max']:.0f}"
                for index, stretch_class in enumerate(classes[1:-1], 1):
                    stretch_class["value"] = (stats["min"] + (stats["max"] - stats["min"])
                                              * index / (len(classes) - 1))
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / layer_file.name
        target.write_text(json.dumps(definition, indent=2, ensure_ascii=False), encoding="utf-8")
        where = " inside the map's area" if extent is not None else ""
        print(f"  {layer_file.stem}: stretch fitted to {dataset.name}{where} "
              f"({stats['min']:.0f} to {stats['max']:.0f})")
        return target
    except Exception as error:
        print(f"  * could not fit {layer_file.name}'s stretch to {dataset.name} ({error}); "
              "using it as it is")
        return None


def adapted_classes_layer_file(layer_file, dataset, folder):
    """adapted_layer_file for a classify colorizer."""
    try:
        definition = json.loads(layer_file.read_text(encoding="utf-8-sig"))
        colorizers = [layer["colorizer"] for layer in definition.get("layerDefinitions", [])
                      if (layer.get("colorizer") or {}).get("type") == "CIMRasterClassifyColorizer"]
        if not colorizers:
            print(f"  * {layer_file.name} has no classified colours to fit; using it as it is")
            return None
        for colorizer in colorizers:
            limits = fit_raster_classes(colorizer, dataset)
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / layer_file.name
        target.write_text(json.dumps(definition, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"  {layer_file.stem}: classes fitted to {dataset.name} ({', '.join(limits)})")
        return target
    except Exception as error:
        print(f"  * could not fit {layer_file.name}'s classes to {dataset.name} ({error}); "
              "using it as it is")
        return None


def add_map_layers(aprx, map_spec, resolved, paths, extent=None):
    """Add and link the layers of one map. FIT_STRETCH_LAYERS and
    FIT_CLASS_LAYERS are added from a copy of their layer file with the
    colours fitted to the data, saved next to the project (a stretch to
    the cells inside `extent`, the area of an event map, if given). Returns the data sources used."""
    specs_by_frame = {(s.frame, s.layer): s for s in resolved}
    sources = set()
    fitted = {}  # (layer name, dataset) -> adapted layer file, made once per map
    for map_obj in aprx.listMaps():
        for name in map_spec.layers:
            spec = specs_by_frame.get((map_obj.name, name))
            if spec is None:
                continue
            layer_file = paths.layer_files / (name + cfg.LAYER_FILE_EXT)
            key = (name, resolved[spec])
            if key not in fitted:
                fitted[key] = adapted_layer_file(layer_file, resolved[spec], Path(aprx.filePath).parent,
                                                 extent if map_obj.name == MAIN else None)
            layer = add_layer(map_obj, fitted[key] or layer_file, name)
            if layer is None:
                continue
            point_layer_at(layer, resolved[spec])
            if name == cfg.FEATHER_LAYER:
                try:
                    style_feather(layer)
                except Exception as error:
                    print(f"  * could not style the feather: {error}")
            source = data_source_of(resolved[spec])
            if source:
                sources.add(source)
            else:
                print(f"  * can't tell the source of {resolved[spec].name} from its name (no "
                      "permission code such as _pp_), so the data sources text leaves it out")
    return sources


def finish_maps(aprx, map_spec, resolved, event, choices, language):
    """Projections, label language and country filters. Run on a freshly
    reopened project: label classes only see the new data's fields after a
    save and reopen."""
    projections = {MAIN: choices.main_projection, LOCATION: choices.location_projection}
    for map_obj in aprx.listMaps():
        if map_obj.name in projections:
            map_obj.spatialReference = projections[map_obj.name]

    for spec in resolved:
        if spec.layer not in map_spec.layers:
            continue
        for map_obj in aprx.listMaps(spec.frame):
            for layer in map_obj.listLayers(spec.layer):
                try:
                    set_label_language(layer, language.label_fields)
                except Exception as error:
                    print(f"  * could not set label language on {layer.name}: {error}")
                if layer.supports("DEFINITIONQUERY"):
                    if spec.layer in choices.features:
                        layer.definitionQuery = choices.features[spec.layer].where
                    elif spec.exclude_affected_country:
                        # ISO3CD holds a country code (VEN) or, for boundary lines, a pair (COL_VEN).
                        layer.definitionQuery = f"ISO3CD NOT LIKE '%{event.iso3.upper()}%'"
                    elif spec.only_affected_country:
                        layer.definitionQuery = f"{spec.only_affected_country} = '{event.iso3.lower()}'"
                if not spec.labels and layer.supports("SHOWLABELS"):
                    layer.showLabels = False


def frame_cameras(layout):
    """{map name: (x, y, scale, width, height)} of each map frame's view, in
    the map's coordinates, so the map tabs can open at the same view."""
    cameras = {}
    for frame in layout.listElements("MAPFRAME_ELEMENT"):
        if frame.map is None:
            continue
        camera = frame.camera
        extent = camera.getExtent()
        cameras[frame.map.name] = (camera.X, camera.Y, camera.scale, extent.width, extent.height)
    return cameras


def pane_layout_xml(tabs, active):
    """ArcGIS Pro's saved window layout: the Contents pane on the left, the
    Catalog pane on the right, and the given tabs open in the middle.
    tabs is a list of (pane name, view id)."""
    now = time.strftime("%Y-%m-%dT%H:%M:%S")
    contents, catalog = str(uuid.uuid4()), str(uuid.uuid4())
    windows = [(str(uuid.uuid4()), name, view_id) for name, view_id in tabs]
    selected = next(unique for unique, name, _ in windows if name == active)
    refs = "".join(f'<UIElement xsi:type="DocumentWindowRef" UniqueId="{unique}" />'
                   for unique, _, _ in windows)
    documents = "".join(
        f'<DocumentWindow UniqueId="{unique}" SerializationId="{name}" Name="{name}" '
        f'ContainerDockedSize="1200,800" IsOpen="true" '
        f'LastActiveDateTime="{now}.{"9" if name == active else "0"}" State="Document">'
        f'<Tag xsi:type="xsd:unsignedInt">{view_id}</Tag></DocumentWindow>'
        for unique, name, view_id in windows)
    tool_windows = "".join(
        f'<ToolWindow UniqueId="{unique}" SerializationId="{name}" Name="{name}" '
        f'ContainerDockedSize="300,800" IsOpen="true" LastActiveDateTime="{now}" State="Docked">'
        f'<Tag xsi:type="xsd:boolean">true</Tag></ToolWindow>'
        for unique, name in ((contents, "esri_core_contentsDockPane"),
                             (catalog, "esri_core_projectDockPane")))
    dock_site = (
        '<DockSiteLayout xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
        'xmlns:xsd="http://www.w3.org/2001/XMLSchema" SerializationFormat="All" Version="2">'
        '<AutoHideHost />'
        '<Content xsi:type="SplitContainer" Orientation="Horizontal" DockedSize="1800,800">'
        f'<UIElement xsi:type="ToolWindowContainer" DockedSize="300,800" SelectedWindowUniqueId="{contents}">'
        f'<UIElement xsi:type="ToolWindowRef" UniqueId="{contents}" /></UIElement>'
        '<UIElement xsi:type="Workspace"><Content xsi:type="TabbedMdiHost">'
        f'<Content xsi:type="TabbedMdiContainer" DockedSize="1200,800" SelectedWindowUniqueId="{selected}">'
        f'{refs}</Content></Content></UIElement>'
        f'<UIElement xsi:type="ToolWindowContainer" DockedSize="300,800" SelectedWindowUniqueId="{catalog}">'
        f'<UIElement xsi:type="ToolWindowRef" UniqueId="{catalog}" /></UIElement>'
        '</Content>'
        f'<DocumentWindows>{documents}</DocumentWindows>'
        f'<ToolWindows>{tool_windows}</ToolWindows>'
        '</DockSiteLayout>')
    return (f"<esriPaneState>\n  <PaneState>{xml_escape(dock_site)}</PaneState>\n"
            f"  <ActivePane>{active}</ActivePane>\n</esriPaneState>")


def edit_project_json(project_file, edit):
    """Edit a closed .aprx's GISProject.json (project items, default
    geodatabase, open views...). An .aprx is a zip file; `edit` is called
    with the parsed JSON and changes it in place."""
    with zipfile.ZipFile(project_file) as archive:
        entries = [(info, archive.read(info)) for info in archive.infolist()]
    index = next(i for i, (info, _) in enumerate(entries) if info.filename == "GISProject.json")
    raw = entries[index][1]
    bom = raw.startswith(b"\xef\xbb\xbf")
    project = json.loads(raw.decode("utf-8-sig"))
    result = edit(project)
    text = json.dumps(project, indent=2, ensure_ascii=False).encode("utf-8")
    entries[index] = (entries[index][0], (b"\xef\xbb\xbf" if bom else b"") + text)

    temporary = project_file.with_suffix(".aprx.tmp")
    with zipfile.ZipFile(temporary, "w") as archive:
        for info, data in entries:
            archive.writestr(info, data, compress_type=info.compress_type)
    temporary.replace(project_file)
    return result


# Project items that only record past work (tool history, notebooks), and
# items that point at files or folders.
HISTORY_ITEM_TYPES = {"GPHistory", "RFxHistory", "Notebook"}
FILE_ITEM_TYPES = {"FolderConnection", "GDB", "GP", "Style"}
GIS_FOLDER_IN_PATH = re.compile(r"(?:^|[\\/])GIS(?:[\\/]|$)", re.IGNORECASE)


def item_target(path_text, folder, gis_folder):
    """Where a project item's path should point, or None if nothing is there.
    A path into a GIS folder (e.g. of the project a template was made in) is
    moved to the same place in this project's GIS folder when that exists,
    even if the old place exists too."""
    match = GIS_FOLDER_IN_PATH.search(path_text)
    if match:
        moved = Path(os.path.normpath(gis_folder / path_text[match.end():]))
        if moved.exists():
            return moved
    path = Path(path_text)
    path = Path(os.path.normpath(path if path.is_absolute() else folder / path))
    return path if path.exists() else None


def relative_to(path, folder):
    try:
        return os.path.relpath(path, folder)
    except ValueError:  # different drive
        return str(path)


def clean_project_items(project, folder, gis_folder):
    """Remove clutter a project inherits from its template: tool and notebook
    history, connections to files that don't exist, and duplicates. Paths
    into another project's GIS folder are moved to this one where the file
    exists. `folder` holds the .aprx. Returns the number of items removed."""
    kept, seen = [], set()
    items = project.get("projectItems", [])
    for item in items:
        kind = item.get("itemType")
        if kind in HISTORY_ITEM_TYPES:
            continue
        path_text = item.get("catalogPath") or ""
        is_file = kind in FILE_ITEM_TYPES and (
            "\\" in path_text or "/" in path_text or path_text.lower().endswith(".stylx"))
        if is_file:  # built-in styles ("ArcGIS 2D") are names, not files
            target = item_target(path_text, folder, gis_folder)
            key = (kind, os.path.normcase(str(target)))
            if target is None or key in seen:
                continue
            seen.add(key)
            item["catalogPath"] = relative_to(target, folder)
            item["pathHint"] = str(target)
            if any(separator in item.get("name", "") for separator in "\\/"):
                item["name"] = target.name
        kept.append(item)
    project["projectItems"] = kept
    return len(items) - len(kept)


def set_default_items(project, folder, paths):
    """Point the project's default geodatabase, toolbox and home folder at
    this CMF (in the JSON; for a closed project such as the template), and
    make sure both appear in the Catalog pane."""
    project["defaultGeoDatabase"] = relative_to(paths.default_geodatabase(), folder)
    project["defaultToolbox"] = relative_to(paths.default_toolbox(), folder)
    project["defaultFolder"] = "."
    present = {(item.get("itemType"), os.path.normcase(item.get("pathHint", "")))
               for item in project.get("projectItems", [])}
    for kind, target in (("GDB", paths.default_geodatabase()), ("GP", paths.default_toolbox())):
        if target.exists() and (kind, os.path.normcase(str(target))) not in present:
            project["projectItems"].append({
                "type": "CIMProjectItem", "iD": str(uuid.uuid4()),
                "catalogPath": relative_to(target, folder), "pathHint": str(target),
                "itemType": kind, "name": target.stem, "pathSaveRelative": True,
            })


def finish_project_file(project_file, cameras, layout_name, page, paths):
    """Final edits to the saved, closed project: remove the template's clutter
    (see clean_project_items) and set the tabs ArcGIS Pro opens. arcpy can't
    do either outside a running ArcGIS Pro, so GISProject.json is edited
    directly."""
    def edit(project):
        removed = clean_project_items(project, project_file.parent, paths.root / "GIS")
        open_views_on_start(project, cameras, layout_name, page)
        return removed
    return edit_project_json(project_file, edit)


def open_views_on_start(project, cameras, layout_name, page):
    """Open the Main map, Location map and layout as tabs when the project
    is opened, the maps at their map frames' views, with the layout in front.
    The open views and window layout are in GISProject.json."""
    paths_by_name = {(item.get("itemType"), item.get("name")): item.get("catalogPath")
                     for item in project.get("projectItems", [])}
    views, tabs = [], []
    for view_id, map_name in enumerate((MAIN, LOCATION), 1):
        path = paths_by_name.get(("Map", map_name))
        if not path or map_name not in cameras:
            continue
        x, y, scale, width, height = cameras[map_name]
        views.append({
            "type": "CIMMapView", "viewableObjectPath": path, "viewType": "esri_mapping_mapPane",
            "instanceID": view_id, "viewingMode": "Map",
            "camera": {"type": "CIMViewCamera", "pitch": -90, "scale": scale, "x": x, "y": y,
                       "z": "NaN", "viewportWidth": width, "viewportHeight": height},
        })
        tabs.append((f"esri_mapping_mapPane_{view_id}", view_id))
    layout_path = paths_by_name.get(("Layout", layout_name))
    if layout_path:
        view_id = len(views) + 1
        width, height = page
        margin = max(width, height) * 0.05
        views.append({
            "type": "CIMLayoutView", "viewableObjectPath": layout_path,
            "viewType": "esri_layouts_layoutPane", "instanceID": view_id,
            "extent": {"xmin": -margin, "ymin": -margin, "xmax": width + margin, "ymax": height + margin},
            "defaultMapFrameName": MAIN,
        })
        tabs.append((f"esri_layouts_layoutPane_{view_id}", view_id))
    if not tabs:
        print("  * could not set the tabs to open: maps and layout not found in the project")
        return

    project["views"] = views
    project["viewLayoutXML"] = pane_layout_xml(tabs, active=tabs[-1][0])


def round_scale_up(scale, fraction=None):
    """Round a scale up to a tidy figure. The step is the value in the series
    1, 2, 5, 10, 20, 50, ... closest (by ratio) to scale * fraction
    (default SCALE_ROUNDING_FRACTION). Returns (rounded scale, step)."""
    if fraction is None:
        fraction = cfg.SCALE_ROUNDING_FRACTION
    target = max(scale * fraction, 1)
    exponent = math.floor(math.log10(target))
    steps = [m * 10 ** e for e in (exponent - 1, exponent, exponent + 1) for m in (1, 2, 5)
             if m * 10 ** e >= 1]
    step = min(steps, key=lambda s: abs(math.log(s / target)))
    return math.ceil(scale / step) * step, step


def zoom_frames(aprx, layout, main_extent=None):
    """Zoom each map frame to its extent layer (see FRAME_EXTENTS), then
    multiply its scale and round it up (see round_scale_up). main_extent
    (an "event" view map's area, in the Main map projection) replaces the
    Main map's extent layer."""
    for frame_name, (layer_name, multiplier) in cfg.FRAME_EXTENTS.items():
        frames = layout.listElements("MAPFRAME_ELEMENT", frame_name)
        use_area = frame_name == MAIN and main_extent is not None
        target = "the disaster's area" if use_area else layer_name
        if use_area:
            layers, multiplier = [None], 1
        else:
            maps = aprx.listMaps(frame_name)
            layers = maps[0].listLayers(layer_name) if maps else []
        if not frames or not layers:
            print(f"  * cannot zoom '{frame_name}': frame or layer '{layer_name}' not found")
            continue
        frame = frames[0]
        try:
            frame.camera.setExtent(main_extent if use_area else frame.getLayerExtent(layers[0], False))
            fitted = frame.camera.scale
            rounded, step = round_scale_up(fitted * multiplier)
            frame.camera.scale = rounded
            times = f" x {multiplier} = 1:{fitted * multiplier:,.0f}" if multiplier != 1 else ""
            print(f"  {frame_name} scale: fitted to {target} 1:{fitted:,.0f}{times}, "
                  f"rounded up (step {step:,}) to 1:{rounded:,}")
        except Exception as error:
            print(f"  * could not zoom '{frame_name}' to {target}: {error}")


MM_PER_PAGE_UNIT = {"MILLIMETER": 1, "CENTIMETER": 10, "INCH": 25.4, "POINT": 25.4 / 72}


def nice_up(value):
    """The smallest number of the form d x 10^n (d = 1..9) that is >= value."""
    power = 10 ** math.floor(math.log10(value))
    digit = math.ceil(round(value / power, 9))
    return digit * power if digit < 10 else 10 * power


def fit_scale_bar(layout):
    """Set the Main map's scale bar to one division of a nice number of km,
    at least SCALE_BAR_MIN_WIDTH of the page's long side wide (the width of
    a landscape page, so a portrait page of the same size gets the same
    bar), keeping its alignment."""
    bars = layout.listElements("MAPSURROUND_ELEMENT", cfg.SCALE_BAR_NAME)
    frames = layout.listElements("MAPFRAME_ELEMENT", MAIN)
    if not bars or not frames:
        print(f"  * cannot fit the scale bar: '{cfg.SCALE_BAR_NAME}' or '{MAIN}' frame not found")
        return
    bar = bars[0]
    try:
        page_mm = max(layout.pageWidth, layout.pageHeight) * MM_PER_PAGE_UNIT[layout.pageUnits]
        scale = frames[0].camera.scale
        min_km = page_mm * cfg.SCALE_BAR_MIN_WIDTH * scale / 1e6
        km = nice_up(min_km)
        # The bar's position is that of its anchor (left, right or centre, as
        # set in the layout); put it back after resizing to keep that alignment.
        anchor_x, anchor_y = bar.elementPositionX, bar.elementPositionY
        cim = bar.getDefinition("V3")
        cim.units = {"uwkid": 9036}  # kilometres
        cim.division, cim.divisions, cim.subdivisions = km, 1, 0
        cim.divisionsBeforeZero = 0
        cim.fittingStrategy = "AdjustFrame"  # the frame follows the bar's length
        cim.unitLabel = cfg.SCALE_BAR_UNIT_LABEL
        for text in (cim.labelSymbol, cim.unitLabelSymbol):
            if text is not None and text.symbol is not None:
                text.symbol.height *= cfg.SCALE_BAR_TEXT_SIZE_FACTOR
        bar.setDefinition(cim)
        bar.elementPositionX, bar.elementPositionY = anchor_x, anchor_y
        width_mm = km * 1e6 / scale
        print(f"  scale bar: {km:g} km, {width_mm:.1f} mm wide "
              f"(at least {min_km:.1f} km = {cfg.SCALE_BAR_MIN_WIDTH:.0%} of the page's long side)")
    except Exception as error:
        print(f"  * could not fit the scale bar: {error}")


def build_map(map_spec, resolved, event, choices, language, paths):
    print(f"\n--- {map_spec.code}: {language.title} ({cfg.LANGUAGE_NAMES[language.code]})")
    version = next_version(paths, map_spec.code)
    base_name = f"{map_spec.code}-{version}-{map_spec.output_name}"
    project_file = paths.map_projects / map_spec.code / f"{base_name}.aprx"
    jpeg_file = paths.map_exports / map_spec.code / version / f"{base_name}.jpg"
    jpeg_file.parent.mkdir(parents=True, exist_ok=True)

    create_project(choices.template, choices.layouts[map_spec.view], project_file, paths)

    # 1. Add the layers, save, and close the project.
    progress("adding the layers")
    aprx = arcpy.mp.ArcGISProject(str(project_file))
    sources = add_map_layers(aprx, map_spec, resolved, paths,
                             choices.event_extent if map_spec.view == "event" else None)
    save_with_retry(aprx)
    del aprx
    gc.collect()  # releases arcpy's file lock on the .aprx

    # 2. Reopen, then finish the maps, zoom, legend, styling, text, export.
    progress("setting projections, labels and filters")
    aprx = arcpy.mp.ArcGISProject(str(project_file))
    finish_maps(aprx, map_spec, resolved, event, choices, language)
    layout = aprx.listLayouts()[0]
    zoom_frames(aprx, layout, choices.event_extent if map_spec.view == "event" else None)
    fit_scale_bar(layout)
    progress("filling in the legend, styling and text")
    fill_legend(layout, aprx.listMaps(MAIN)[0], language, choices.features)
    style_layout(layout)
    update_text(layout, map_spec, version, event, language, sources, choices.main_projection,
                base_name, paths)
    fit_text_boxes(layout)
    add_donor_logos(aprx, layout, event.donors(language.code), paths)
    save_with_retry(aprx)
    progress("exporting the JPEG")
    layout.exportToJPEG(str(jpeg_file), resolution=event.jpeg_dpi)
    cameras = frame_cameras(layout)
    layout_name, page = layout.name, (layout.pageWidth, layout.pageHeight)
    del layout, aprx
    gc.collect()

    # 3. Remove the template's clutter; open the maps and layout as tabs.
    progress("tidying the project")
    try:
        removed = finish_project_file(project_file, cameras, layout_name, page, paths)
        print(f"  removed {removed} leftover project items inherited from the template")
    except Exception as error:
        print(f"  * could not tidy the project or set its tabs: {error}")

    print(f"  project: {project_file.relative_to(paths.root)}")
    print(f"  jpeg:    {jpeg_file.relative_to(paths.root)}")
    return project_file, jpeg_file


# =============================================================================
# Run steps (called in turn by main)
# =============================================================================

@dataclass(frozen=True)
class Run:
    """The project and the maps to build on this run."""
    paths: ProjectPaths
    event: Event
    template: Path
    maps: list        # MapSpecs to build (find_data puts the chosen layer for each LayerChoice)
    specs: list       # LayerSpecs those maps use
    started: float    # time.time() at the start
    preferred_datasets: dict  # layer name -> file name (PREFERRED_DATASETS)
    preferred_features: dict  # layer name -> definition query (PREFERRED_FEATURES)
    notes: tuple = ()  # warnings from find_data, printed before building


# Testing only: dataset choices for the example projects, kept in the
# development repository next to the real file this script links to.
TEST_DATASETS_FILE = Path(__file__).resolve().parent / "tools" / "test_data" / "preferred_datasets.json"


def test_dataset_choices(root):
    """The example project's dataset and feature choices from
    TEST_DATASETS_FILE (for --test-datasets), as (datasets, features). Only
    in a test copy of a project."""
    if not (root / TEST_MARKER).is_file():
        raise SystemExit(f"--test-datasets is for testing only, and {root} has no {TEST_MARKER} file.")
    if not TEST_DATASETS_FILE.is_file():
        raise SystemExit(f"--test-datasets: {TEST_DATASETS_FILE} not found. It is only in the "
                         "development repository.")
    choices = json.loads(TEST_DATASETS_FILE.read_text(encoding="utf-8")).get(root.name)
    if choices is None:
        raise SystemExit(f"--test-datasets: no entry for {root.name} in {TEST_DATASETS_FILE}.")
    print(f"Testing: dataset choices from {TEST_DATASETS_FILE}")
    return choices.get("datasets", {}), choices.get("features", {})


def maps_for_disaster(all_maps, disaster_type):
    """The maps to build (MAPS_TO_RUN, in the order of MAPS), each code in
    the version made for this disaster type, else the one for every type.
    Returns (maps, notes on the codes with no version for it)."""
    wanted = [m.code for m in all_maps if cfg.MAPS_TO_RUN is None or m.code in cfg.MAPS_TO_RUN]
    maps, notes = [], []
    for code in dict.fromkeys(wanted):
        versions = {map_key(m)[1]: m for m in all_maps if m.code == code}
        chosen = versions.get(disaster_type or None) or versions.get(None)
        if chosen:
            maps.append(chosen)
        else:
            notes.append(f"{code} is only made for {', '.join(sorted(versions))}, not for this "
                          f"disaster ({disaster_type or 'type unknown'}), so it is left out")
    return maps, notes


def start_run(project_folder=None, test_datasets=False):
    """Find the project, read its event details and check the config.
    project_folder: any folder inside the project; by default this file's
    folder or, failing that, the working directory. test_datasets: add the
    example project's choices from TEST_DATASETS_FILE to PREFERRED_DATASETS."""
    starts = [Path(project_folder)] if project_folder else [SCRIPT_DIR, Path.cwd()]
    root = next((r for r in (find_project_root(s.absolute()) for s in starts) if r), None)
    if root is None:
        raise SystemExit(f"No project folder (with event_description.json and GIS/) found above "
                         f"{starts[0]}. Run the script from inside the project, or add "
                         "--project <a folder inside the project>.")
    paths = ProjectPaths.from_root(root)
    event = Event.from_json(root / "event_description.json")
    print(f"Map automation for {event.operation_id} ({root})")
    if not event.disaster_type:
        raise SystemExit(
            f"\nThe type of disaster is not given in {root / 'event_description.json'}.\n"
            "Open that file in a text editor and add a line like this one before the last }, "
            "with your disaster type:\n"
            '    "hazard_category": "Flood"\n'
            "(e.g. Earthquake, Flood, Flash Flood, Tropical Cyclone). Put a comma at the end of "
            "the line above it.\n"
            "Or set DISASTER_TYPE in map_automation_pro_config.py. Then run again.")
    from_where = "DISASTER_TYPE in the config" if cfg.DISASTER_TYPE else "hazard_category in event_description.json"
    print(f"Disaster type {event.disaster_type} ({from_where}), "
          f"country language {event.language or '(none)'}, GLIDE {event.glide}, "
          f"test mode {'ON' if cfg.TEST_MODE else 'off'}")

    all_maps, problems = validate_config()
    if problems:
        print("\nConfig problems:")
        for problem in problems:
            print("  -", problem)
        raise SystemExit("Fix map_automation_pro_config.py and run again.")

    template = paths.templates / cfg.TEMPLATE_FILE
    if not template.is_file():
        raise SystemExit(f"Template not found: {template}")

    maps, notes = maps_for_disaster(all_maps, event.disaster_type)
    for note in notes:
        print("  *", note)
    if not maps:
        raise SystemExit("No maps to build.")
    check_languages(maps, event)
    used_names = {name for m in maps for name in m.layers}
    specs = [s for s in cfg.LAYERS if s.layer in used_names]
    print("Maps to build: " + ", ".join(f"{m.code} ({map_language(m)}, {m.view} view)" for m in maps))
    preferred, features = dict(cfg.PREFERRED_DATASETS), dict(cfg.PREFERRED_FEATURES)
    if test_datasets:
        test_choices, test_features = test_dataset_choices(root)
        preferred.update(test_choices)
        features.update(test_features)
    return Run(paths, event, template, maps, specs, time.time(), preferred, features)


def check_languages(maps, event):
    """Stop if event_description.json lacks the disclaimer, donor credit or
    donors in a map's language."""
    problems, missing = [], {}
    for map_spec in maps:  # map languages are checked against LANGUAGE_NAMES by validate_config
        for field in event.missing_fields(map_language(map_spec)):
            missing.setdefault(field, []).append(map_spec.code)
    if missing:
        problems.append("event_description.json is missing these fields, written in the map "
                        "language. Add them (next to the English ones, which have no _XX ending):\n"
                        + "\n".join(f"      {field}  (for {', '.join(codes)})"
                                    for field, codes in missing.items()))
    if problems:
        print("\nLanguage problems:")
        for problem in problems:
            print("  -", problem)
        raise SystemExit("Fix these and run again.")


def set_languages(run, resolved):
    """Each map's language, its admin name fields and country name. Stops if
    the admin data has a name field in neither the map nor the country
    language. Returns {map code: MapLanguage}."""
    languages, problems = {}, []
    admin0 = admin0_dataset(resolved)
    for map_spec in run.maps:
        code = map_language(map_spec)
        fields, map_problems = admin_label_fields(map_spec, resolved, code, run.event)
        problems += map_problems
        if not map_problems:
            country = country_name(admin0, fields.get("0") or f"ADM0_{code}", run.event)
            level_names = {}
            for name in map_spec.layers:
                match = ADMIN_LINE_LAYER.match(name)
                label = match and admin_level_name(match.group(1), code, run.event)
                if label:
                    level_names[name] = label
            title, _ = map_title(map_spec, code, run.event)
            languages[map_spec.code] = MapLanguage(code, fields, country, level_names, title)
            used = ", ".join(fields.values()) or "no admin names"
            print(f"  {map_spec.code}: {cfg.LANGUAGE_NAMES[code]}; country '{country}'; labels from {used}")
    if problems:
        print("\nLabel field problems:")
        for problem in problems:
            print("  -", problem)
        raise SystemExit("Choose other admin data, or change the map's language, and run again.")
    return languages


def find_data(run):
    """Find the dataset for each layer and, for choose_feature layers, the
    feature to show (both may ask questions), then clip the CLIP_TO_LAND
    layers' data to the land and make the feather. This is the first step
    that asks anything: the data chosen here (e.g. the shake map) sets the
    area of "event" view maps, asked about with the layout. Each LayerChoice
    in the maps' layers is replaced by the layer chosen for its view.
    Returns (the run with those maps, {LayerSpec: dataset Path},
    {layer name: ChosenFeature})."""
    print("Finding data")
    specs = run.specs + event_area_specs(run)  # the area's data, even if no map shows it
    feather_specs = [s for s in specs if s.layer == cfg.FEATHER_LAYER]
    to_resolve = [s for s in specs if s not in feather_specs]
    clipping = any(s.layer in cfg.CLIP_TO_LAND for s in specs)
    extra_land = clipping and not any(s.layer == cfg.LAND_LAYER for s in specs)
    if extra_land:  # the land is needed for clipping, though no map shows it
        to_resolve.append(land_spec())
    resolved = resolve_datasets(to_resolve, run.event, run.paths, run.preferred_datasets)
    chosen, chosen_data = resolve_layer_choices(run.maps, run.event, run.paths, run.preferred_datasets)
    resolved.update(chosen_data)
    maps, notes = apply_layer_choices(run.maps, chosen)
    run = replace(run, maps=maps, specs=run.specs + list(chosen_data), notes=run.notes + tuple(notes))
    if clipping:
        land = next((d for s, d in resolved.items() if s.layer == cfg.LAND_LAYER), None)
        if extra_land:
            resolved.pop(land_spec(), None)
        clip_layers_to_land(resolved, land)
    features = {}
    for spec, dataset in resolved.items():
        if spec.choose_feature and spec.layer not in features:
            chosen = choose_feature(spec, dataset, run.paths, run.preferred_features)
            if chosen:
                features[spec.layer] = chosen
    if feather_specs:
        feather = make_feather(admin0_dataset(resolved), run.event, run.paths)
        if feather:
            resolved.update({spec: feather for spec in feather_specs})
    for spec, dataset in resolved.items():
        for_view = f" ({spec.view} maps)" if spec.view else ""
        print(f"  {spec.frame:12} {spec.layer + for_view:32} -> {dataset.name}")
    for name, chosen in features.items():
        print(f"  {'':12} {name:32} shows {chosen.where}")
    return run, resolved, features


def ask_questions(run, resolved, features, languages):
    """Ask how the area of the event maps is found (if there are any), the
    projections, then a layout for each view (unless set in the config),
    saying how wide the view's area is compared with its height. Returns the
    RunChoices used for every map."""
    has_event = any(m.view == "event" for m in run.maps)
    method = choose_event_area_method(run, resolved, languages) if has_event else None
    scramble_url = run.paths.data_scramble_sheet_url()
    main_projection = projection_setting(cfg.MAIN_MAP_PROJECTION, MAIN, "MAIN_MAP_PROJECTION", scramble_url)
    location_projection = projection_setting(cfg.LOCATION_MAP_PROJECTION, LOCATION,
                                             "LOCATION_MAP_PROJECTION", scramble_url, main=main_projection)
    layouts, event_extent = {}, None
    for view in dict.fromkeys(m.view for m in run.maps):
        codes = [m.code for m in run.maps if m.view == view]
        if view == "event":
            area = cfg.EVENT_AREAS[run.event.disaster_type]
            if method == "auto":
                event_extent = event_area(run.event.disaster_type, resolved, main_projection)
                what = f"{area.description} inside the country"
            else:
                event_extent = admin1_extent(resolved, method, main_projection, area.margin)
                what = f"admin 1 regions {', '.join(method)}"
            hint = shape_hint(f"the area of {', '.join(codes)} ({what}, plus {area.margin:.0%} on every side)",
                              event_extent)
        else:
            admin0 = admin0_dataset(resolved)
            hint = shape_hint(f"the country ({', '.join(codes)})",
                              country_extent(admin0, main_projection)) if admin0 else ""
        layouts[view] = choose_layout(run.paths, view, codes, hint)
    choices = RunChoices(run.template, layouts, main_projection, location_projection, event_extent, features)

    print(f"\nMain map:     {pretty_name(main_projection)}")
    print(f"Location map: {pretty_name(location_projection)}")
    for view, layout in layouts.items():
        codes = ", ".join(m.code for m in run.maps if m.view == view)
        print(f"Layout:       {layout.stem} ({codes})")
    return choices


def check_before_building(run, resolved, languages):
    """Print warnings about missing layer files, translations, default files,
    data and donor logos. The maps are still built."""
    paths = run.paths
    warnings = check_layer_files(run.specs, paths) + list(run.notes)
    for map_spec in run.maps:
        language = languages[map_spec.code]
        missing = untranslated_text(map_spec, language, paths, run.event)
        if missing:
            warnings.append(f"{map_spec.code}: no {language.code} translation in TRANSLATIONS for "
                            f"{', '.join(repr(m) for m in missing)}, so these stay in English")
        unnamed = [n for n in legend_layers(map_spec)
                   if ADMIN_LINE_LAYER.match(n) and n not in language.level_names]
        if unnamed:
            warnings.append(f"{map_spec.code}: no admin level names in ADMIN_LEVEL_NAMES for "
                            f"'{run.event.iso3}' ({', '.join(unnamed)}), so the legend keeps the "
                            "layer files' labels")
        _, untitled = map_title(map_spec, language.code, run.event)
        if untitled:
            warnings.append(f"{map_spec.code}: no {language.code} plural for admin level(s) "
                            f"{', '.join(untitled)} in ADMIN_LEVEL_NAMES for '{run.event.iso3}', so "
                            "the title says 'admin-N regions'")
    warnings += [f"{path} not found, so ArcGIS Pro will ask for it when a new project is opened"
                 for path in (paths.default_geodatabase(), paths.default_toolbox()) if not path.exists()]
    warnings += [f"no data found for '{s.layer}' ({s.frame}): {s.prefix} {s.pattern} in {s.folder}"
                 for s in run.specs if s not in resolved]
    for code in dict.fromkeys(language.code for language in languages.values()):
        field = Event.field_name("donors", code)
        donors = run.event.donors(code)
        warnings += [f"no logo found for the donor '{donor}' ({field}) in {paths.logos} (add one "
                     "there, or to DONOR_LOGOS in the config), so the donor logo placeholder stays "
                     "on the map" for donor in donors if donor_logo(donor, paths) is None]
        if not donors:
            warnings.append(f"no donors listed in {field} in event_description.json, so the "
                            f"{code} maps get no donor logo")
    if not warnings:
        print("No problems found.")
        return
    print("Warnings (these maps will still be built):")
    for warning in warnings:
        print("  -", warning)


def clear_old_outputs(run):
    """In testing mode, delete the previous outputs; otherwise do nothing."""
    if not cfg.TEST_MODE:
        print("Test mode is off: previous outputs are kept, and new versions added.")
        return
    print("Test mode: deleting previous outputs")
    clear_outputs(run.paths)


def build_maps(run, resolved, choices, languages):
    """Build, export and tidy every map of the run."""
    for map_spec in run.maps:
        map_resolved = {s: d for s, d in resolved.items()
                        if s.layer in map_spec.layers and s.view in (None, map_spec.view)}
        build_map(map_spec, map_resolved, run.event, choices, languages[map_spec.code], run.paths)
    print(f"\nDone: {len(run.maps)} map(s) in {time.time() - run.started:.0f}s")


def main():
    parser = argparse.ArgumentParser(description="MapAction map automation for ArcGIS Pro.")
    parser.add_argument("--project", type=Path,
                        help="any folder inside the project (default: the folder this script is in)")
    parser.add_argument("--test-datasets", action="store_true",
                        help="testing only: use the example project's dataset choices from "
                             "tools/test_data/preferred_datasets.json instead of asking")
    args = parser.parse_args()

    run = start_run(args.project, args.test_datasets)
    print()
    run, resolved, features = find_data(run)
    print("\nMap languages")
    languages = set_languages(run, resolved)
    choices = ask_questions(run, resolved, features, languages)
    print()
    check_before_building(run, resolved, languages)
    print()
    clear_old_outputs(run)
    build_maps(run, resolved, choices, languages)


if __name__ == "__main__":
    main()
