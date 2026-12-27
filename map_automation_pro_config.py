"""Settings for the map automation script (map_automation_pro.py).

Event details (country ISO3, GLIDE number, time zone, language, producer
contact, disclaimer, donor credits, JPEG resolution) are NOT set here: they
are read from event_description.json at the root of the project folder.
This file only holds what is specific to the map automation itself.
"""

from typing import NamedTuple


# --- What to run ------------------------------------------------------------

# Testing mode deletes every previous output of this script (the map-code
# folders in 33_Map_Projects and 34_Map_Products_MapAction) before running,
# so each run starts clean. It only works in a project folder that contains a
# TEST_ENVIRONMENT.txt file, so it can never wipe outputs in a live project.
TEST_MODE = True

# Map codes to build on this run. None builds every map in MAPS below.
MAPS_TO_RUN = ["MA801", "MA802", "MA803", "MA804", "MA805", "MA806"]
# English and Spanish versions together. MA901 needs Spanish texts (_ES
# fields) in event_description.json, e.g. in the Venezuela test copy, not
# Nepal's or Mozambique's:
# MAPS_TO_RUN = ["MA801", "MA901"]


# --- Questions asked at the start of a run ------------------------------------
# Leave a setting as None to be asked each run, or fill it in to skip the question.

# Projection of the Main map. "WGS84" (ArcGIS Pro default: latitude/longitude),
# a UTM zone such as "UTM 19N", or an EPSG/ESRI code such as "EPSG:32619".
MAIN_MAP_PROJECTION = None

# Projection of the Location map: as above, or "SAME" for the Main map's.
LOCATION_MAP_PROJECTION = None

# Layout: name of a .pagx file in <map_templates>/321_arcpro, without the
# extension, e.g. "landscape_a3", for every map. Maps of different views
# (see VIEWS below) cover areas of different shapes, so the question is asked
# once per view; to set them separately, give one per view, e.g.
# {"national": "portrait_a3", "event": "landscape_a3"}.
LAYOUT = None


# --- The disaster -------------------------------------------------------------

# Type of disaster, e.g. "earthquake". Maps made for one type only (MapSpec
# disaster_type below) are built for this type. None reads it from
# hazard_category in event_description.json (e.g. "Earthquake"; upper or
# lower case doesn't matter). The script stops if neither gives one.
DISASTER_TYPE = None


# --- Languages ----------------------------------------------------------------
# Each map has a map language (MapSpec.language below): the language of the
# map's audience. The country language is language_iso2 in
# event_description.json: the main language of the affected country.
#
# The map language sets:
#   - the marginalia: title and summary (written in it in the MapSpec), the
#     disclaimer, donor credit and donors (from event_description.json:
#     default_disclaimer_text, default_donor_credits and donors in English,
#     the same with _ES, _FR ... added for other languages; the run stops if
#     a map needs one that is missing), the legend, data sources, producer
#     and the layout's fixed text (TRANSLATIONS below);
#   - the admin name fields used for the country name and labels (ADM0_xx,
#     ADM1_xx, ADM2_xx). Where the data has no field in the map language, the
#     country language's is used (e.g. ADM1_ES on an English map of
#     Venezuela); with neither, the run stops.

# Maps with no language set are in English.

# Languages maps can be made in: code -> the language's own name, as the
# off-page 'language' element shows it.
LANGUAGE_NAMES = {
    "EN": "English",
    "ES": "Español",
}

# Fixed English text on the maps and its translations. Used for legend
# labels (from the layer files' symbols, whole labels only), LEGEND_HEADINGS,
# the producer line, and phrases in the layout's own fixed text (e.g. "Data
# Sources"). English text with no translation here stays English, with a
# warning before the maps are built.
TRANSLATIONS = {
    "ES": {
        # Layout text and producer
        "Data Sources": "Fuentes de datos",
        "Map created by": "Mapa elaborado por",
        "Scan for latest maps": "Escanee para ver los mapas más recientes",
        "Produced by": "Producido por",
        # Legend labels and headings
        "National capital": "Capital nacional",
        "City": "Ciudad",
        "Airport (large)": "Aeropuerto (grande)",
        "Airport (medium)": "Aeropuerto (mediano)",
        "Seaport": "Puerto marítimo",
        "Coastline": "Línea de costa",
        "International": "Internacional",
        "Admin 1": "Admin 1",
        "Admin 2": "Admin 2",
        "admin-1 regions": "regiones administrativas de nivel 1",
        "admin-2 regions": "regiones administrativas de nivel 2",
        "River": "Río",
        "Lake": "Lago",
        "Primary road": "Carretera principal",
        "Secondary road": "Carretera secundaria",
        "Rail": "Ferrocarril",
        "Elevation (m)": "Elevación (m)",
        "People per pixel ({cell_size})": "Personas por píxel ({cell_size})",
        # Disaster types (hazard_category), after the country name in the heading
        "Earthquake": "Terremoto",
        "Flash flood": "Inundación repentina",
        "Flood": "Inundación",
        "Flood extent": "Extensión de la inundación",
        # Earthquakes (Modified Mercalli Intensity classes)
        "Shake intensity (MMI)": "Intensidad sísmica (MMI)",
        "Epicentre (magnitude {mag})": "Epicentro (magnitud {mag})",
        "I (Not Felt)": "I (No sentido)",
        "II - III (Weak)": "II - III (Débil)",
        "IV (Light)": "IV (Ligero)",
        "V (Moderate)": "V (Moderado)",
        "VI (Strong)": "VI (Fuerte)",
        "VII (Very Strong)": "VII (Muy fuerte)",
        "VIII (Severe)": "VIII (Severo)",
        "IX (Violent)": "IX (Violento)",
        "X+ (Extreme)": "X+ (Extremo)",
    },
}


# --- Template ---------------------------------------------------------------

# Base project in <map_templates>/321_arcpro. Each map starts as a copy of it;
# its own maps and layouts are replaced by the chosen .pagx layout.
TEMPLATE_FILE = "arcpro_templates_automation.aprx"


# --- Folders inside the standard project structure ---------------------------

# Base folders come from cmf_description.json; these ArcGIS Pro subfolders sit
# inside them.
LAYER_FILES_SUBFOLDER = "3121_arcpro"   # inside 312_Layer_files
TEMPLATES_SUBFOLDER = "321_arcpro"      # inside 32_Map_Templates
LAYER_FILE_EXT = ".lyrx"

# Each new project's default geodatabase and toolbox: the empty placeholders
# in the standard CMF's 6_Pro_Default_Files folder (relative to the project
# root). Without them ArcGIS Pro asks for them every time a project is opened.
PRO_DEFAULT_FILES_FOLDER = "GIS/6_Pro_Default_Files"
DEFAULT_GEODATABASE = "MapActionDefault.gdb"
DEFAULT_TOOLBOX = "Default.tbx"


# --- Data selection ---------------------------------------------------------

# Prefix of global datasets (e.g. wrl_admn_adx_py_..._worldcountries.shp;
# the world admin patterns below match ad0 or adx, as projects name them
# either way).
WORLD_PREFIX = "wrl"

# Fixed dataset choices for layers whose pattern matches several files.
# Any layer not listed here is asked about at the start of the run when
# several files match. Layer name: file name, e.g.
#   "admn_ad1_py_all_reference": "ven_admn_ad1_py_s1_ine_pp_state_fixGeom.shp",
# For a LayerChoice (see LAYER_CHOICES below), give the choice's name. It is
# asked once for each view, so the file can also be given per view, e.g.
#   "phys_riv_ln": {"national": "ven_phys_riv_ln_s1_naturalearth_pp.shp",
#                   "event": "ven_phys_riv_ln_s3_osm_pp.shp"},
PREFERRED_DATASETS = {
}

# Fixed feature choices for layers that show one feature of their data (see
# choose_feature in LayerSpec below), as a definition query. Checked before
# asking. Layer name: query, e.g.
#   "evnt_epi_pt_usgs": "id = 'us6000t7zp'",
PREFERRED_FEATURES = {
}

# Country name shown on every map, whatever its language. None reads it from
# the admin 0 data, in the map language (ADM0_xx, see "Languages" above).
COUNTRY_NAME = None

# How each data source (the lower-case source part of data file names, e.g.
# ven_admn_ad0_py_s1_<ine>_pp_country.shp) is written in the map's data
# sources text, by map language.
# English: the project's own source list comes first: 06_source.csv in
# 2_Active_Data/200_data_name_lookup (its Description column). "EN" here is
# only used for sources missing from it, so it is None for the sources it
# lists. Sources only some copies of 06_source.csv list (gmted, ghsl, un...)
# have an English name here too.
# Other languages: from here only. A source with no name in the map language
# is shown in English (or as it is), with a warning.
SOURCE_NAMES = {
    # In 06_source.csv
    "alertnet": {"EN": None, "ES": "Alertnet"},
    "amb": {"EN": None, "ES": "Servicio de ambulancias"},
    "aster": {"EN": None, "ES": "Advanced Spaceborne Thermal Emission and Reflection Radiometer"},
    "bart": {"EN": None, "ES": "Collins Bartholomew"},
    "ciesin": {"EN": None, "ES": "Center for International Earth Science Information Network"},
    "civdef": {"EN": None, "ES": "Defensa civil nacional"},
    "clusteragriculture": {"EN": None, "ES": "Clúster de Agricultura"},
    "clustercccm": {"EN": None, "ES": "Clúster de CCCM"},
    "clusterearlyrecovery": {"EN": None, "ES": "Clúster de Recuperación Temprana"},
    "clusteremergcomms": {"EN": None, "ES": "Clúster de Telecomunicaciones de Emergencia"},
    "clusteremergshelter": {"EN": None, "ES": "Clúster de Alojamiento de Emergencia"},
    "clusterhealth": {"EN": None, "ES": "Clúster de Salud"},
    "clusterlogistics": {"EN": None, "ES": "Clúster de Logística"},
    "clusternutrition": {"EN": None, "ES": "Clúster de Nutrición"},
    "clusterprotection": {"EN": None, "ES": "Clúster de Protección"},
    "clusterwash": {"EN": None, "ES": "Clúster de WASH"},
    "conred": {"EN": None, "ES": "Coordinadora Nacional para la Reducción de Desastres"},
    "dominode": {"EN": None, "ES": "Dominode"},
    "esri": {"EN": None, "ES": "ESRI"},
    "eudasm": {"EN": None, "ES": "European Digital Archive of Soil Maps"},
    "europatech": {"EN": None, "ES": "Europa Technology"},
    "fact": {"EN": None, "ES": "Equipo de Evaluación y Coordinación en el Terreno"},
    "fao": {"EN": None, "ES": "Organización de las Naciones Unidas para la Alimentación y la Agricultura"},
    "fbos": {"EN": None, "ES": "Oficina de Estadística de Fiyi"},
    "feat": {"EN": None, "ES": "Flash Environmental Assessment Tool"},
    "fire": {"EN": None, "ES": "Servicio de bomberos"},
    "gadm": {"EN": None, "ES": "GADM Global Administrative Areas"},
    "gaul": {"EN": None, "ES": "Global Administrative Unit Layers"},
    "ge": {"EN": None, "ES": "Google Earth"},
    "geobnd": {"EN": None, "ES": "geoboundaries.org"},
    "geodar": {"EN": "Geodar", "ES": "Geodar"},
    "geoeye": {"EN": None, "ES": "GeoEye"},
    "ghs": {"EN": "Global Human Settlement Layer", "ES": "Global Human Settlement Layer"},
    "ghsl": {"EN": "Global Human Settlement Layer", "ES": "Global Human Settlement Layer"},
    "gist": {"EN": None, "ES": "Geographic Information Support Team"},
    "gmted": {"EN": "GMTED", "ES": "GMTED"},
    "googleearth": {"EN": None, "ES": "Google Earth"},
    "govd": {"EN": None, "ES": "Gobierno regional"},
    "govl": {"EN": None, "ES": "Gobierno local"},
    "govn": {"EN": None, "ES": "Gobierno nacional"},
    "gppd": {"EN": "Global power plant database", "ES": "Global Power Plant Database"},
    "gps": {"EN": None, "ES": "GPS"},
    "gpw": {"EN": None, "ES": "Gridded Population of the World"},
    "grump": {"EN": None, "ES": "Global Rural-Urban Mapping Project"},
    "hit": {"EN": None, "ES": "Hazard Identification Tool"},
    "hydrosheds": {"EN": None, "ES": "HydroSHEDS"},
    "igad": {"EN": None, "ES": "Autoridad Intergubernamental para el Desarrollo"},
    "insarag": {"EN": None, "ES": "INSARAG"},
    "iscgm": {"EN": None, "ES": "ISCGM Global Mapping"},
    "jdf": {"EN": None, "ES": "MDE de J. de Ferranti (al norte de SRTM)"},
    "landsat": {"EN": None, "ES": "Landsat Geocover"},
    "landscan": {"EN": None, "ES": "LandScan"},
    "mag": {"EN": None, "ES": "Mines Advisory Group"},
    "mapaction": {"EN": None, "ES": "MapAction"},
    "mapstor": {"EN": None, "ES": "Mapas topográficos rusos escaneados (MapStor)"},
    "merlin": {"EN": None, "ES": "Merlin"},
    "met": {"EN": None, "ES": "Servicio meteorológico nacional"},
    "mil": {"EN": None, "ES": "Fuerzas armadas nacionales"},
    "mimu": {"EN": None, "ES": "Myanmar Information Management Unit"},
    "mix": {"EN": None, "ES": "Varias fuentes"},
    "modis": {"EN": None, "ES": "Moderate Resolution Imaging Spectroradiometer"},
    "msf": {"EN": None, "ES": "Médicos Sin Fronteras"},
    "navteq": {"EN": None, "ES": "Navteq"},
    "nga": {"EN": None, "ES": "National Geospatial-Intelligence Agency"},
    "ngagn": {"EN": None, "ES": "Nomenclátor GeoNames de la NGA"},
    "ngashore": {"EN": None, "ES": "Líneas de costa de la NGA"},
    "noaa": {"EN": None, "ES": "Administración Nacional Oceánica y Atmosférica (NOAA)"},
    "npa": {"EN": None, "ES": "Ayuda Popular Noruega"},
    "ocha3w": {"EN": None, "ES": "Base de datos 3W de OCHA"},
    "osm": {"EN": None, "ES": "OpenStreetMap"},
    "ourairports": {"EN": None, "ES": "Our Airports"},
    "oxfam": {"EN": None, "ES": "Oxfam"},
    "phc": {"EN": None, "ES": "Censo de Población y Vivienda de Tonga"},
    "police": {"EN": None, "ES": "Servicio de policía"},
    "salb": {"EN": None, "ES": "Second Administrative Level Boundaries"},
    "spcsdd": {"EN": None, "ES": "Secretaría de la Comunidad del Pacífico, División de Estadística para el Desarrollo"},
    "srtm": {"EN": None, "ES": "Shuttle Radar Topography Mission"},
    "statoid": {"EN": None, "ES": "Statoid: datos de unidades administrativas"},
    "tdos": {"EN": None, "ES": "Departamento de Estadística de Tonga"},
    "trmm": {"EN": None, "ES": "Tropical Rainfall Measuring Mission"},
    "tsf": {"EN": None, "ES": "Telecom Sin Fronteras"},
    "un": {"EN": "UN", "ES": "ONU"},
    "uncs": {"EN": None, "ES": "Sección de Cartografía de la ONU"},
    "undac": {"EN": None, "ES": "Equipo de las Naciones Unidas para la Evaluación y Coordinación en Casos de Desastre"},
    "undp": {"EN": None, "ES": "Programa de las Naciones Unidas para el Desarrollo"},
    "unfis": {"EN": None, "ES": "Servicios de Información de Campo de OCHA"},
    "ungiwg": {"EN": None, "ES": "UNGIWG Core Geodatabase"},
    "unhic": {"EN": None, "ES": "Centro de Información Humanitaria de la ONU"},
    "unicef": {"EN": None, "ES": "UNICEF"},
    "unifad": {"EN": None, "ES": "Fondo Internacional de Desarrollo Agrícola"},
    "uniom": {"EN": None, "ES": "Organización Internacional para las Migraciones"},
    "unknown": {"EN": None, "ES": "Desconocida"},
    "unma": {"EN": None, "ES": "Servicio de las Naciones Unidas de Actividades relativas a las Minas"},
    "unocha": {"EN": None, "ES": "OCHA"},
    "unosat": {"EN": None, "ES": "UNOSAT"},
    "unrw": {"EN": None, "ES": "ReliefWeb"},
    "unsdit": {"EN": None, "ES": "UN-SDI-T"},
    "unwfp": {"EN": None, "ES": "Programa Mundial de Alimentos"},
    "unwho": {"EN": None, "ES": "Organización Mundial de la Salud"},
    "usams": {"EN": None, "ES": "Servicio Cartográfico del Ejército de EE. UU."},
    "usgs": {"EN": None, "ES": "USGS"},
    "usnhc": {"EN": None, "ES": "Centro Nacional de Huracanes de EE. UU."},
    "utpcl": {"EN": None, "ES": "Colección de mapas de la Biblioteca Perry-Castañeda, Universidad de Texas"},
    "vmap": {"EN": None, "ES": "Vmap"},
    "watmis": {"EN": "Water Mission", "ES": "Water Mission"},  # in the live 06_source.csv only
    "wdpa": {"EN": None, "ES": "Base de Datos Mundial sobre Áreas Protegidas"},
    "wfp": {"EN": None, "ES": "Programa Mundial de Alimentos"},
    "wiki": {"EN": None, "ES": "Wikipedia"},
    "worldpop": {"EN": None, "ES": "World Pop"},
    "worldports": {"EN": None, "ES": "World Port Index"},
    # Not in 06_source.csv
    "ine": {"EN": "INE", "ES": "INE"},
    "naturalearth": {"EN": "Natural Earth", "ES": "Natural Earth"},
    "ocha": {"EN": "OCHA", "ES": "OCHA"},  # 06_source.csv only has "unocha"
    "worldportindex": {"EN": "World Port Index", "ES": "World Port Index"},
}


# --- Layers -------------------------------------------------------------------

class LayerSpec(NamedTuple):
    """One layer that can be added to a map frame.

    layer   -- layer file name without extension (in 312_Layer_files/3121_arcpro)
    pattern -- dataset file pattern, after the prefix (e.g. "_admn_ad0_py_*.shp")
    folder  -- subfolder of 2_Active_Data holding the data
    frame   -- map in the template to add it to ("Main map" or "Location map")
    prefix  -- "country" (affected country ISO3), "world" (WORLD_PREFIX) or "region" ("reg")
    exclude_affected_country -- hide the affected country's own features (for
               neighbouring-country layers; the country has its own layers)
    only_affected_country -- name of a field holding the lower-case ISO3 code
               (e.g. "iso3_lower"): show only the affected country's features
    labels  -- False turns the layer's labels off
    choose_feature -- fields describing each feature (e.g. ("mag", "place")):
               if the data has several features (passing the layer file's own
               definition query), the user chooses one to show, or all. They
               are listed by the first field, largest first. The chosen
               feature's values can go in its legend label (LEGEND_LABELS).
    view    -- leave out: set by the script on a LayerChoice's chosen layer,
               which only the maps of that view use
    """
    layer: str
    pattern: str
    folder: str
    frame: str
    prefix: str = "country"
    exclude_affected_country: bool = False
    only_affected_country: str = ""
    labels: bool = True
    choose_feature: tuple = ()
    view: str = None


MAIN = "Main map"
LOCATION = "Location map"

# LAYERS is the catalogue of every layer the script knows how to add: a plain
# list in which each line is one LayerSpec (the fields described above,
# filled in by position, then any optional ones by name). A map doesn't use
# all of them: each map in MAPS below lists the layer names it wants, and
# each name is looked up here. A name can appear twice, once for the Main map
# and once for the Location map, to go in both.
#
# For example:
#   LayerSpec("admn_ad0_py_all_thematic", "_admn_ad0_py_*.shp", "202_admn", MAIN)
# means: style the layer with admn_ad0_py_all_thematic.lyrx; its data is the
# shapefile in 2_Active_Data/202_admn whose name matches
# <iso3>_admn_ad0_py_*.shp (e.g. npl_admn_ad0_py_s1_ocha_pp.shp); and it
# goes in the Main map.
#
# Keep the patterns general (no supplier or country in them), so they work in
# any response. If several files match, the user is asked which to use at
# the start of the run (unless PREFERRED_DATASETS above says).
LAYERS = [
    # Main map
    LayerSpec("admn_ad0_py_all_thematic", "_admn_ad0_py_*.shp", "202_admn", MAIN),
    LayerSpec("evnt_epi_pt_usgs", "_evnt_epi_pt_*.shp", "213_evnt", MAIN,
              choose_feature=("mag", "place")),
    LayerSpec("evnt_shk_py_usgs", "_evnt_shk_py_*.shp", "213_evnt", MAIN),
    LayerSpec("evnt_fld_py_all", "_evnt_fld_py_*.shp", "213_evnt", MAIN),
    LayerSpec("stle_stl_pt_natearth_cap-city", "_stle_stl_pt_*_nat*earth*.shp", "229_stle", MAIN),
    LayerSpec("tran_air_pt_ourairports_lrg-med", "_tran_air_pt_*.shp", "232_tran", MAIN),
    LayerSpec("tran_por_pt_worldports", "_tran_por_pt_*.shp", "232_tran", MAIN,
              only_affected_country="iso3_lower", labels=False),
    LayerSpec("elev_cst_ln_all", "_elev_cst_ln_*.shp", "211_elev", MAIN),
    LayerSpec("admn_ad0_ln_all_reference", "_admn_ad0_ln_*.shp", "202_admn", MAIN),
    LayerSpec("admn_ad0_ln_all_thematic", "_admn_ad0_ln_*.shp", "202_admn", MAIN),
    # Roads: one layer file per source and road class, numbered by rank, so
    # each class can come from its own file (some sources split roads by
    # class, e.g. Venezuela's OSM roads). Natural Earth has two classes.
    LayerSpec("tran_rds_ln_natearth_1prm", "_tran_rds_ln_*_nat*earth*.shp", "232_tran", MAIN),
    LayerSpec("tran_rds_ln_natearth_2sec", "_tran_rds_ln_*_nat*earth*.shp", "232_tran", MAIN),
    # Railways: any source (every feature drawn), or OSM main-line track only.
    LayerSpec("tran_rrd_ln_all", "_tran_rrd_ln_*.shp", "232_tran", MAIN),
    LayerSpec("tran_rrd_ln_osm", "_tran_rrd_ln_*_osm*.shp", "232_tran", MAIN),
    LayerSpec("phys_riv_ln_natearth", "_phys_riv_ln_*_nat*earth*.shp", "221_phys", MAIN),
    LayerSpec("phys_lak_py_natearth", "_phys_lak_py_*_nat*earth*.shp", "221_phys", MAIN),
    # OpenStreetMap versions of the layers above: more detailed than Natural
    # Earth (made for 1:10,000,000 and smaller scales), for larger-scale maps.
    # Their layer files style on OSM's fclass field.
    LayerSpec("stle_stl_pt_osm_cap-city", "_stle_stl_pt_*_osm*.shp", "229_stle", MAIN),
    LayerSpec("tran_rds_ln_osm_0mtw", "_tran_rds_ln_*_osm*.shp", "232_tran", MAIN),  # motorway and trunk
    LayerSpec("tran_rds_ln_osm_1prm", "_tran_rds_ln_*_osm*.shp", "232_tran", MAIN),
    LayerSpec("tran_rds_ln_osm_2sec", "_tran_rds_ln_*_osm*.shp", "232_tran", MAIN),
    LayerSpec("tran_rds_ln_osm_3trt", "_tran_rds_ln_*_osm*.shp", "232_tran", MAIN),
    LayerSpec("tran_rds_ln_osm_4unc", "_tran_rds_ln_*_osm*.shp", "232_tran", MAIN),
    LayerSpec("tran_rds_ln_osm_5res", "_tran_rds_ln_*_osm*.shp", "232_tran", MAIN),
    LayerSpec("tran_rds_ln_osm_6trk", "_tran_rds_ln_*_osm*.shp", "232_tran", MAIN),
    LayerSpec("tran_rds_ln_osm_7svc", "_tran_rds_ln_*_osm*.shp", "232_tran", MAIN),
    LayerSpec("tran_rds_ln_osm_8foo", "_tran_rds_ln_*_osm*.shp", "232_tran", MAIN),  # footway, path, pedestrian, steps
    LayerSpec("tran_rds_ln_osm_9oth", "_tran_rds_ln_*_osm*.shp", "232_tran", MAIN),  # everything else
    LayerSpec("phys_riv_ln_osm", "_phys_riv_ln_*_osm*.shp", "221_phys", MAIN),
    LayerSpec("phys_lak_py_osm", "_phys_lak_py_*_osm*.shp", "221_phys", MAIN),
    LayerSpec("admn_ad1_ln_all_reference", "_admn_ad1_ln_*.shp", "202_admn", MAIN),
    LayerSpec("admn_ad1_ln_all_thematic", "_admn_ad1_ln_*.shp", "202_admn", MAIN),
    LayerSpec("admn_ad2_ln_all_reference", "_admn_ad2_ln_*.shp", "202_admn", MAIN),
    LayerSpec("elev_dem_ras_all", "_elev_dem_ras_*.tif", "211_elev", MAIN),
    LayerSpec("elev_hsh_ras_all", "_elev_hsh_ras_*.tif", "211_elev", MAIN),
    # Population: people per cell (a count, e.g. GHS or WorldPop 100 m)
    LayerSpec("popu_pop_ras_all", "_popu_pop_ras_*.tif", "223_popu", MAIN),
    LayerSpec("admn_ad1_py_all_reference", "_admn_ad1_py_*.shp", "202_admn", MAIN),
    LayerSpec("admn_ad1_py_all_thematic", "_admn_ad1_py_*.shp", "202_admn", MAIN),
    LayerSpec("admn_ad2_py_all_reference", "_admn_ad2_py_*.shp", "202_admn", MAIN),
    LayerSpec("admn_adx_ln_all_reference", "_admn_ad[0x]_ln_*.shp", "202_admn", MAIN,
              prefix="world", exclude_affected_country=True),
    # The feather's data is made by the script (see FEATHER_LAYER below), so
    # its pattern and folder are not used to find data.
    LayerSpec("carto_fea_py_all", "_carto_fea_py_*.shp", "207_carto", MAIN),
    # Without the affected country: the layers above style it, and its name
    # is in the map title.
    LayerSpec("admn_adx_py_all_reference", "_admn_ad[0x]_py_*.shp", "202_admn", MAIN,
              prefix="world", exclude_affected_country=True),

    # Location map
    # LayerSpec("carto_fea_py_all", "_carto_fea_py_*.shp", "207_carto", LOCATION),  # disabled for now
    LayerSpec("elev_cst_ln_all", "_elev_cst_ln_*.shp", "211_elev", LOCATION),
    LayerSpec("admn_ad1_ln_all_location", "_admn_ad1_ln_*.shp", "202_admn", LOCATION),
    LayerSpec("admn_adx_ln_all_location", "_admn_ad[0x]_ln_*.shp", "202_admn", LOCATION, prefix="world"),
    LayerSpec("admn_ad0_py_all_location", "_admn_ad0_py_*.shp", "202_admn", LOCATION),
    LayerSpec("admn_adx_py_all_location", "_admn_ad[0x]_py_*.shp", "202_admn", LOCATION,
              prefix="world", exclude_affected_country=True),
]


class LayerChoice(NamedTuple):
    """One map layer that can come from several sources, each with its own
    layer file (e.g. Natural Earth or OpenStreetMap roads, which are styled
    on different fields). A map lists the choice's name, not its layers.

    name   -- the name maps use in their layers, e.g. "tran_rds_ln_1prm"
    layers -- the LAYERS entries (same frame) it chooses between. The files
              matching any of their patterns are offered together, and the
              layer whose pattern the chosen file matches (the first, if
              several do) is added to the map, with its own layer file.
    frame  -- the map frame, as in LayerSpec

    The choice is made once for each view (VIEWS below), as the views show
    different scales: Natural Earth suits small scales (1:10,000,000 and
    smaller), OpenStreetMap larger ones.

    A layer can belong to several choices. If two choices on one map pick
    the same layer, only the upper one is kept.
    """
    name: str
    layers: tuple
    frame: str = MAIN


LAYER_CHOICES = [
    LayerChoice("stle_stl_pt_cap-city", ("stle_stl_pt_natearth_cap-city", "stle_stl_pt_osm_cap-city")),
    # Natural Earth has no motorway class: its primary roads include them. If
    # it is chosen for both, the map keeps one Natural Earth primary road
    # layer (the upper one).
    LayerChoice("tran_rds_ln_0mtw", ("tran_rds_ln_natearth_1prm", "tran_rds_ln_osm_0mtw")),
    LayerChoice("tran_rds_ln_1prm", ("tran_rds_ln_natearth_1prm", "tran_rds_ln_osm_1prm")),
    LayerChoice("tran_rds_ln_2sec", ("tran_rds_ln_natearth_2sec", "tran_rds_ln_osm_2sec")),
    # OSM railway files match both patterns, so get the OSM layer file (listed first).
    LayerChoice("tran_rrd_ln", ("tran_rrd_ln_osm", "tran_rrd_ln_all")),
    LayerChoice("phys_riv_ln", ("phys_riv_ln_natearth", "phys_riv_ln_osm")),
    LayerChoice("phys_lak_py", ("phys_lak_py_natearth", "phys_lak_py_osm")),
]

# --- Views: the area each map shows -----------------------------------------
# Each map (MapSpec view below) has a view, which sets the area its Main map
# shows:
#   "national" -- the whole affected country (FRAME_EXTENTS below);
#   "event"    -- the area the disaster hit, worked out from the disaster's
#                 data (EVENT_AREAS below, by disaster type).
# The Location map is the same in both (FRAME_EXTENTS).
VIEWS = ("national", "event")


class EventArea(NamedTuple):
    """How the area of an "event" view map is found, for one disaster type.

    layer       -- the layer whose features give the area (one of the map's layers)
    where       -- which of its features: a query on the layer's data
    margin      -- space added on every side, as a fraction of the area's
                   larger side (width or height)
    description -- what the area is, for the layout question
    automatic   -- False: the features' extent is not a useful area (e.g.
                   flood detections scattered over the whole country), so
                   the user must choose admin 1 regions (EVENT_AREA below).
                   The features still give each region's overlap with the
                   disaster, shown in that question.
    """
    layer: str
    where: str
    margin: float
    description: str
    automatic: bool = True


# Disaster type (lower case, as DISASTER_TYPE) -> how its area is found.
EVENT_AREAS = {
    # Shake intensity 6 or more: VI (Strong, yellow on the map) and above.
    # PARAMVALUE is the intensity in USGS ShakeMap's polygons (mi.shp), which
    # the standard layer file is classified on.
    "earthquake": EventArea("evnt_shk_py_usgs", "PARAMVALUE >= 6", 0.05,
                            "shake intensity VI (Strong) or more"),
    # Every flood extent polygon (any source: UNOSAT, Copernicus EMS, ...).
    # Not automatic: detections are scattered over the whole country.
    "flood": EventArea("evnt_fld_py_all", "", 0.05, "the flooded areas", automatic=False),
}

# How the full extent of the affected area (the area of "event" view maps)
# is found. None asks at the start of the run. "auto" works it out from the
# disaster's data (EVENT_AREAS; only where automatic). A list of admin 1
# P-codes (e.g. ["MZ03", "MZ05"]) uses those regions, plus EVENT_AREAS'
# margin.
EVENT_AREA = None

# Each map frame is zoomed to the full extent of this layer, then its scale is
# multiplied (the Location map shows a wider area than the country itself) and
# rounded UP, so the layer is never clipped. For "event" view maps the Main
# map is zoomed to the event's area instead (EVENT_AREAS), then rounded up.
FRAME_EXTENTS = {
    MAIN: ("admn_ad0_py_all_thematic", 1),
    LOCATION: ("admn_ad0_py_all_location", 2),
}

# The rounding step is about this fraction of the scale, picked from the
# series 1, 2, 5, 10, 20, 50, ... So steps grow with the scale: e.g.
# 1:100,000 to 1:1,000,000 rounds to 5,000, 10,000, 20,000 or 50,000. At 1/20
# a map is zoomed out by under 8%.
SCALE_ROUNDING_FRACTION = 1 / 20

# The Main map's scale bar (layout element of this name) shows one division of
# the smallest "nice" number of km (1-9, 10-90, 100-900, ... x 10^n) that
# makes it at least this fraction of the page's long side (the width of a
# landscape page, so portrait and landscape get the same bar). It keeps the layout's
# alignment (the anchor point set in the layout stays put).
SCALE_BAR_NAME = "scale_bar"
SCALE_BAR_MIN_WIDTH = 0.05
# Its number and unit label are this many times the layout's text size, and
# the unit label reads SCALE_BAR_UNIT_LABEL.
SCALE_BAR_TEXT_SIZE_FACTOR = 2
SCALE_BAR_UNIT_LABEL = "km"

# --- Clipping to land -------------------------------------------------------
# The data of these layers covers the sea too (USGS's shake map is a
# rectangle), so after it is chosen the script clips a copy of it to the land:
# the polygons of LAND_LAYER's data (the world's countries). The copy goes
# next to the original, with CLIPPED_SUFFIX added to its name, e.g.
#   ven_evnt_shk_py_s3_usgs_pp_mi75.shp -> ven_evnt_shk_py_s3_usgs_pp_mi75_ocean_clipped.shp
# and the maps use it. An existing copy is reused if it is newer than both
# inputs (in TEST_MODE it is always remade). Files already ending in
# CLIPPED_SUFFIX are never offered as a layer's data, as they are made here.
CLIP_TO_LAND = ["evnt_shk_py_usgs"]
LAND_LAYER = "admn_adx_py_all_reference"
CLIPPED_SUFFIX = "_ocean_clipped"

# --- Feather (fades everything outside the affected country) -----------------
# The feather layer's data is made fresh by the script, in the same way as
# MapAction's Data Scramble toolbox (tool "2.1 Create Feather"): the admin 0
# polygon used for the maps is erased from the global background polygon. The
# result is saved in 2_Active_Data/207_carto with the toolbox's file name,
#   <iso3>_carto_fea_py_mapaction_pp_faded_<admin 0 name ending>.shp
# e.g. ven_carto_fea_py_mapaction_pp_faded_country.shp. An existing file is
# reused if it is newer than both inputs (in TEST_MODE it is always remade).
FEATHER_LAYER = "carto_fea_py_all"
FEATHER_BACKGROUND = "207_carto/wrl_carto_ext_py_s0_esri_pp_globalBackground.shp"  # in 2_Active_Data

# The feather's symbol replaces the layer file's: FEATHER_STEPS stacked white
# fills, each FEATHER_STEP_PT points (on the page, whatever the map's scale)
# further from the country's border. Their opacities are set so the fade gets
# stronger in equal steps away from the border; the outermost fill is 100%
# opaque. 10 fills, 10 pt apart: 10% at the border, 20% from 10 pt ... and
# white from 90 pt, so the fade is 100 pt (about 35 mm) wide.
FEATHER_STEPS = 10
FEATHER_STEP_PT = 10

# --- Donor logos ----------------------------------------------------------------
# The layout's donor logo placeholder (a picture of this file name, in
# 315_Logos/Placeholder) is replaced by the logos of the donors listed in
# event_description.json ("donors"), side by side and fitted inside the
# placeholder's box. With no donors listed, the placeholder is removed.
LOGOS_SUBFOLDER = "315_Logos"   # inside 31_Resources (next to 312_Layer_files)
LOGO_PLACEHOLDER_IMAGE = "Placeholder_donor_logo"
LOGO_GAP_MM = 2   # space between logos

# Logo of each donor, as a file or folder inside 315_Logos. Donor names are
# matched ignoring case, punctuation and a leading article ("the", "los"...).
# Donor names in other languages (donors_ES ...) need their own entry. A donor not listed
# here uses the 315_Logos folder of the same name, if there is one (its first
# .png, else .jpg ... picture, preferring RGB over CMYK).
DONOR_LOGOS = {
    "German Federal Foreign Office": "German Federal Foreign Office/ELdZ_UL_en2/JPEG_RGB_600dpi/ELdZ_Uni_rgb_en.jpg",
    "GFFO": "German Federal Foreign Office/ELdZ_UL_en2/JPEG_RGB_600dpi/ELdZ_Uni_rgb_en.jpg",
    "FCDO": "DFID-UKAID/ukaid.jpg",
    "UK aid": "DFID-UKAID/ukaid.jpg",
    "USAID": "BHA-USAID/usaid.png",
    "BHA": "BHA-USAID/usaid.png",
    "United States": "US_State_Dept/US_flag__US_State_Dept_specs.png",
    "Estados Unidos": "US_State_Dept/US_flag__US_State_Dept_specs.png",
    "US State Department": "US_State_Dept/US_flag__US_State_Dept_specs.png",
    "Netherlands Ministry of Foreign Affairs": "Netherlands/MinForeign_Affairs_Netherlands.JPG",
    "H2H Network": "H2H/H2HNetwork_logo_full_lockup_BLACK_RGB.png",
}

# The legend lists every Main map layer except these: background layers, and
# layers whose symbol has no label (or repeats another layer's label).
LEGEND_EXCLUDE = [
    "carto_fea_py_all",
    "elev_hsh_ras_all",
    "admn_ad0_py_all_thematic",
    "admn_ad1_py_all_reference",
    "admn_ad1_py_all_thematic",
    "admn_ad2_py_all_reference",
    "admn_adx_py_all_reference",
    "admn_adx_ln_all_reference",
]

# What each country calls its admin levels, by language, for the legend
# labels of admin boundary lines (admn_ad1_ln_..., admn_ad2_ln_...). Keyed by
# the affected country's lower-case ISO3 code, then admin level. English maps
# show "English (country language)", e.g. "State (Estado)"; maps in other
# languages show the country language's name, e.g. "Estado". Countries or
# levels missing here keep the layer file's label (e.g. "Admin 1"), with a
# warning.
# "plural" is the lower-case plural in each map language, for the {admin1},
# {admin2} ... placeholders in map titles ("Country overview with {admin1}
# and topography" -> "... with states and ..."). Without it the title says
# "admin-1 regions" (translated in TRANSLATIONS), with a warning.
ADMIN_LEVEL_NAMES = {
    "ven": {
        "1": {"EN": "State", "ES": "Estado",
              "plural": {"EN": "states", "ES": "estados"}},
        "2": {"EN": "Municipality", "ES": "Municipio",
              "plural": {"EN": "municipalities", "ES": "municipios"}},
        "3": {"EN": "Parish", "ES": "Parroquia",
              "plural": {"EN": "parishes", "ES": "parroquias"}},
    },
    "npl": {  # country language English, so English maps show the English name only
        "1": {"EN": "Province", "plural": {"EN": "provinces"}},
        "2": {"EN": "District", "plural": {"EN": "districts"}},
        "3": {"EN": "Palika", "plural": {"EN": "palikas"}},
    },
    "moz": {
        "1": {"EN": "Province", "PT": "Província",
              "plural": {"EN": "provinces", "PT": "províncias"}},
        "2": {"EN": "District", "PT": "Distrito",
              "plural": {"EN": "districts", "PT": "distritos"}},
        "3": {"EN": "Administrative Post", "PT": "Posto Administrativo",
              "plural": {"EN": "administrative posts", "PT": "postos administrativos"}},
    },
}

# Raster layers whose layer file's stretch (colours and legend labels, e.g.
# "-20" to "5035" m) is fitted to the chosen data's values: the script adds
# them from a fitted copy of the layer file, saved next to the map's project
# (.aprx). The standard layer file is not changed.
FIT_STRETCH_LAYERS = ["elev_dem_ras_all"]

# Raster layers whose layer file's classes (limits and legend labels) are
# fitted to the chosen data, in the same way: rasters of counts (people per
# cell). The colours and the number of classes stay the layer file's. The
# classes are 0 to the first limit, then limits from the series
# CLASS_LIMIT_STEPS x 10^n (0.1, 0.3, 1, 3, 10, 30 ...), the last class
# reaching the data's largest value. The last class starts at the first
# limit at or above CLASS_TOP_PERCENTILE of the cells above 0 (so about 1% of
# the populated cells are in it), e.g. 0, 1, 3, 10, 30, 100, 300, 14,241 for
# 100 m cells. Labels have as many decimals as the smallest limit needs.
FIT_CLASS_LAYERS = ["popu_pop_ras_all"]
CLASS_LIMIT_STEPS = (1, 3)
CLASS_TOP_PERCENTILE = 99

# Legend headings: the legend hides layer names and headings, except for
# these layers, which show this heading above their symbols.
LEGEND_HEADINGS = {
    "elev_dem_ras_all": "Elevation (m)",
    "evnt_shk_py_usgs": "Shake intensity (MMI)",
    # {cell_size}: the raster's cell size, e.g. "100 m × 100 m" or "30″ × 30″"
    "popu_pop_ras_all": "People per pixel ({cell_size})",
}

# Legend labels for layers whose layer file's symbol has none (or the wrong
# one). {field} is filled in from the feature chosen for the layer (see
# choose_feature in LayerSpec), e.g. the epicentre's magnitude; without a
# chosen feature, the brackets holding it are left out.
LEGEND_LABELS = {
    "admn_ad0_ln_all_thematic": "International",
    "evnt_epi_pt_usgs": "Epicentre (magnitude {mag})",
}

# Layers whose legend only lists the classes seen on the map (e.g. not the
# shake intensities outside the map's area).
LEGEND_VISIBLE_CLASSES_ONLY = ["evnt_shk_py_usgs"]

# Legend text (labels and headings) wraps onto a new line at this width (mm).
# Wide enough for the usual labels, e.g. "Epicentre (magnitude 7.5)"; a
# heading wider than this breaks before its bracket instead ("People per
# pixel" / "(100 m × 100 m)"). Headings are given the labels' font size.
LEGEND_WRAP_WIDTH_MM = 55

# Legend columns, by the shape of the layout's page.
LEGEND_COLUMNS_LANDSCAPE = 1
LEGEND_COLUMNS_PORTRAIT = 2

# Text boxes get their own white background, except inside these layout
# groups: each gets one white background for the whole group instead, at this
# opacity (percent; 75 = 25% transparent). Groups not in the chosen layout
# are ignored.
GROUP_BACKGROUNDS = {
    "Marginalia: data source elements": 75,  # bottom right: map number ... GLIDE number
}

# Text boxes made taller when their text needs more lines (a cautious
# estimate). Each grows upwards, and the elements above it in its layout
# group move up to make room.
FIT_TEXT_BOXES = ["data_sources"]


# --- Maps ---------------------------------------------------------------------

class MapSpec(NamedTuple):
    """One map product.

    code        -- map code, e.g. "MA901"
    output_name -- used in the output file names: <code>-<version>-<output_name>.aprx/.jpg
                   (not translated)
    title, summary -- text for the layout's title and summary elements, in
                   the map language
    layers      -- layer names to add, top of the drawing order first. Each name
                   is added to every map frame that has a LayerSpec for it.
                   A name can also be a LayerChoice (LAYER_CHOICES), replaced
                   by the layer chosen for the map's view.
    language    -- map language: a code in LANGUAGE_NAMES, e.g. "EN" or "ES".
                   None means English. See "Languages" above.
    view        -- the area the Main map shows: "national" (the country) or
                   "event" (the area the disaster hit). See VIEWS above.
    disaster_type -- build this map only for this type of disaster (lower case,
                   e.g. "earthquake"; see DISASTER_TYPE). None: for every
                   disaster. A map code can be given several times, once
                   per disaster type, as each type's map differs.

    Instead of `layers`, a map can start from another map's layers and change
    them (only the layers are taken from it, not the title or language):
    layers_from   -- code of the other map, e.g. "MA801"
    remove_layers -- its layers to leave out
    replace_layers -- its layers to swap for others in the same place:
                     {"old layer": "new layer"}
    add_layers    -- layers to add, each drawn directly above a layer already
                     in the list: {"new layer": "layer it goes above"}. Several
                     added above the same layer keep their order here, top first.
    Layers are removed first, then replaced, then added. layers_from takes
    the other map made for the same disaster type, else the one for all types.
    """
    code: str
    output_name: str
    title: str
    summary: str
    layers: list = None
    language: str = None
    layers_from: str = None
    remove_layers: list = None
    add_layers: dict = None
    view: str = "national"
    disaster_type: str = None
    replace_layers: dict = None


# Location map layers shared by every reference map.
_LOCATION_LAYERS = [
    "admn_ad1_ln_all_location",
    "admn_adx_ln_all_location",
    "admn_ad0_py_all_location",
    "admn_adx_py_all_location",
]

MAPS = [
    MapSpec(
        code="MA801",
        output_name="country-overview-with-admin1-and-boundaries",
        title="Country overview with {admin1} and topography",
        summary="Country overview with topography displayed",
        layers=[
            "carto_fea_py_all",  # on top, so it fades everything outside the country
            "stle_stl_pt_cap-city",
            "tran_air_pt_ourairports_lrg-med",
            "tran_por_pt_worldports",
            "elev_cst_ln_all",
            "admn_ad0_ln_all_reference",
            "admn_ad1_ln_all_reference",
            "phys_lak_py",
            "phys_riv_ln",  # under the lakes
            "admn_adx_ln_all_reference",
            "elev_hsh_ras_all",  # multiply blend: shades the DEM and everything below
            "elev_dem_ras_all",
            "admn_ad1_py_all_reference",
            "admn_ad0_py_all_thematic",
            "admn_adx_py_all_reference",
        ] + _LOCATION_LAYERS,
        language="EN",
    ),
    # MA801 in Spanish
    MapSpec(
        code="MA901",
        output_name="country-overview-with-admin1-and-boundaries-ES",
        title="Panorama del país con {admin1} y topografía",
        summary="Panorama del país con la topografía",
        layers_from="MA801",
        language="ES",
    ),
    # MA801 without the topography
    MapSpec(
        code="MA802",
        output_name="country-overview-with-admin1-boundaries",
        title="Country overview with {admin1}",
        summary="Country overview with admin 1 boundaries",
        layers_from="MA801",
        remove_layers=["elev_dem_ras_all", "elev_hsh_ras_all"],
        language="EN",
    ),
]



# --- Event maps: MA803 to MA806 for each disaster type -------------------------
# Situation overview: the disaster itself, over the area it hit ("event"
# view). They are the same for every disaster type except for the
# disaster's own layers, so each type is described once in DISASTER_MAPS
# below and its four maps are made from that (_event_maps):
#   MA803 "Disaster extent", titled for the type (e.g. "Shake intensity",
#         "Flood extent"): MA802 with the disaster's layers, the hillshade
#         directly above its main layer (Multiply blending shades it), roads
#         and railways, and the admin boundaries in the thematic style (grey,
#         not the reference style's purple: here they are not the subject)
#   MA804 MA803 with the topography (DEM, under the hillshade) instead of the
#         disaster's main layer
#   MA805 MA803 without the disaster's main layer and the hillshade, with
#         admin 2 boundaries. As on MA802, the admin areas are the subject,
#         so the reference style.
#   MA806 MA803 with the population instead of the disaster's main layer
# A disaster type needs an EVENT_AREAS entry too (how the maps' area is found).


class DisasterMaps(NamedTuple):
    """What MA803 to MA806 show for one disaster type.

    disaster_type -- lower case, as in EVENT_AREAS (e.g. "flood")
    disaster      -- the disaster in the summaries ("... affected by the flood")
    title         -- MA803's title: its name for the disaster extent
    output_name   -- MA803's output name (in its file names)
    summary       -- MA803's summary
    main_layer    -- the disaster's main layer (e.g. the shake map), which
                     MA804 to MA806 replace or remove
    layers        -- the disaster's layers on MA803, each with the layer it
                     goes directly above (main_layer above the admin 1
                     polygons; other layers, such as the epicentre, stay on
                     MA804 to MA806)
    """
    disaster_type: str
    disaster: str
    title: str
    output_name: str
    summary: str
    main_layer: str
    layers: dict


DISASTER_MAPS = [
    DisasterMaps(
        disaster_type="earthquake",
        disaster="earthquake",
        title="Shake intensity",
        output_name="situation-overview-shake-intensity",
        summary="Shake intensity of the earthquake (Modified Mercalli Intensity) and its epicentre",
        main_layer="evnt_shk_py_usgs",
        layers={
            "evnt_epi_pt_usgs": "carto_fea_py_all",  # on top, so never faded
            "evnt_shk_py_usgs": "admn_ad1_py_all_thematic",  # 50% transparent, over the admin polygons
        },
    ),
    DisasterMaps(
        disaster_type="flood",
        disaster="flood",
        title="Flood extent",
        output_name="situation-overview-flood-extent",
        summary="Extent of the flood",
        main_layer="evnt_fld_py_all",
        layers={
            "evnt_fld_py_all": "admn_ad1_py_all_thematic",  # 50% transparent, over the admin polygons
        },
    ),
]


def _event_maps(d):
    """MA803 to MA806 for one DisasterMaps."""
    return [
        MapSpec(
            code="MA803",
            output_name=d.output_name,
            title=d.title,
            summary=d.summary,
            view="event",
            disaster_type=d.disaster_type,
            layers_from="MA802",
            replace_layers={
                "admn_ad0_ln_all_reference": "admn_ad0_ln_all_thematic",
                "admn_ad1_ln_all_reference": "admn_ad1_ln_all_thematic",
                "admn_ad1_py_all_reference": "admn_ad1_py_all_thematic",
            },
            add_layers={
                **d.layers,
                "elev_hsh_ras_all": d.main_layer,
                "tran_rds_ln_0mtw": "elev_cst_ln_all",
                "tran_rds_ln_1prm": "elev_cst_ln_all",
                "tran_rds_ln_2sec": "elev_cst_ln_all",
                "tran_rrd_ln": "elev_cst_ln_all",
            },
            language="EN",
        ),
        MapSpec(
            code="MA804",
            output_name="affected-area-overview-with-admin1-and-topography",
            title="Affected area overview with {admin1} and topography",
            summary=f"Area affected by the {d.disaster}, with admin 1 boundaries and topography",
            view="event",
            disaster_type=d.disaster_type,
            layers_from="MA803",
            replace_layers={d.main_layer: "elev_dem_ras_all"},
            language="EN",
        ),
        MapSpec(
            code="MA805",
            output_name="affected-area-overview-with-admin1-and-admin2",
            title="Affected area overview with {admin1} and {admin2}",
            summary=f"Area affected by the {d.disaster}, with admin 1 and admin 2 boundaries",
            view="event",
            disaster_type=d.disaster_type,
            layers_from="MA803",
            remove_layers=[d.main_layer, "elev_hsh_ras_all"],
            replace_layers={
                "admn_ad0_ln_all_thematic": "admn_ad0_ln_all_reference",
                "admn_ad1_ln_all_thematic": "admn_ad1_ln_all_reference",
                "admn_ad1_py_all_thematic": "admn_ad1_py_all_reference",
            },
            add_layers={
                "admn_ad2_ln_all_reference": "phys_lak_py",  # under the admin 1 lines
                "admn_ad2_py_all_reference": "admn_ad0_py_all_thematic",  # under the admin 1 polygons
            },
            language="EN",
        ),
        MapSpec(
            code="MA806",
            output_name="affected-area-population-density",
            title="Population density",
            summary=f"Population (people per pixel) in the area affected by the {d.disaster}",
            view="event",
            disaster_type=d.disaster_type,
            layers_from="MA803",
            replace_layers={d.main_layer: "popu_pop_ras_all"},
            language="EN",
        ),
    ]


MAPS += [spec for d in DISASTER_MAPS for spec in _event_maps(d)]
