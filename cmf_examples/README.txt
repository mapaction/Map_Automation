EXAMPLE PROJECTS FOR TESTING
============================

The example projects (cut-down copies of real Crash Move Folders) are too
large for git, so they are kept on MapAction's Google Drive. Git ignores
everything in this folder except this file.

Downloads
---------

All three are in one Google Drive folder:
    https://drive.google.com/drive/folders/1auF9PEoyUWLgyvp3YEsLJoin4JLtnSqO

2026-ven-001 (Venezuela, about 165 MB zipped)
    https://drive.google.com/file/d/1rwdjYo-BfsXqSQZRnfDomONZzTryoMhy/view

2026-moz-001 (Mozambique, about 165 MB zipped)
    https://drive.google.com/file/d/1isFJFBFTcasueej6Llrx99iF8D7Hhp-f/view

2026-npl-001 (Nepal, about 190 MB zipped)
    https://drive.google.com/file/d/1nj-BOtyhl_dZxTQaZcGRTCSvJmVPTdOo/view

(Uploaded with rclone, which replaces each file in place on later uploads,
so these links stay the same.)

Tester versions (for people who only run the script: unzip anywhere,
double-click GIS\7_Python\map_automation\run_map_automation.bat; they
hold real copies of the script, settings with TEST_MODE = False, and the
.bat; made with "python tools/zip_example.py <project> --tester"):

2026-ven-001_tester.zip
    https://drive.google.com/file/d/11AKwHo4Fzy1PumFCXyJhzOdN4ahSHScx/view

2026-moz-001_tester.zip
    https://drive.google.com/file/d/1-PaE6Zv1-VSjB1JfQu5IOJrD8d87R3ra/view


1) Download
-----------

Download the zip file(s) above and unzip each one into this folder
(cmf_examples). Each zip holds one top-level folder named after the project.

Careful: Windows "Extract All" suggests a folder named after the zip, which
gives a doubled folder (cmf_examples\2026-ven-001\2026-ven-001). Extract to
cmf_examples itself, or move the inner folder up a level.


2) Check the folder structure
-----------------------------

It should look like this (only the main folders are shown):

    Map_Automation\                      (the repository)
      map_automation_pro.py
      map_automation_pro_config.py
      cmf_examples\
        README.txt                       (this file)
        2026-ven-001\
          cmf_description.json
          event_description.json
          TEST_ENVIRONMENT.txt
          GIS\
            2_Active_Data\               (the GIS data: 202_admn, 207_carto, ...)
            3_Mapping\
              31_Resources\
              32_Map_Templates\
              33_Map_Projects\           (empty: the script's .aprx outputs)
              34_Map_Products_MapAction\ (empty: the script's JPEG outputs)
            6_Pro_Default_Files\
            7_Python\
              map_automation\            (empty until step 3)

event_description.json and the GIS folder must be directly inside
2026-ven-001, not one level further down. (Older zips have an empty
7_Python\71_Jupyter\map_automation folder instead; step 3 creates the new
folder, and the old map_automation folder can be deleted.)


3) Set up the symlinks
----------------------

The script, its settings file and the double-click launcher
(run_map_automation.bat) live at the top of the repository. Each
example project needs links (symlinks) to them in its
GIS\7_Python\map_automation folder, so it always runs the
current version.

Creating symlinks on Windows needs Developer Mode turned on:
Settings > System > For developers > Developer Mode.

Then, in PowerShell, from the repository folder (Map_Automation):

    New-Item -ItemType Directory -Force cmf_examples\2026-ven-001\GIS\7_Python\map_automation
    Set-Location cmf_examples\2026-ven-001\GIS\7_Python\map_automation
    cmd /c mklink map_automation_pro.py ..\..\..\..\..\map_automation_pro.py
    cmd /c mklink map_automation_pro_config.py ..\..\..\..\..\map_automation_pro_config.py
    cmd /c mklink run_map_automation.bat ..\..\..\..\..\run_map_automation.bat
    Get-ChildItem

(The three mklink lines work in a Command Prompt too, without "cmd /c".
PowerShell's own New-Item -ItemType SymbolicLink needs admin rights, so use
mklink.)

Get-ChildItem should list all three files as links (mode "-a---l").
For another example project, replace 2026-ven-001 with its folder name.

Then run the test from that folder, as described in the repository's
README.md ("Running the script"):

    "2", "19N", "0", "2" | & "C:\Program Files\ArcGIS\Pro\bin\Python\Scripts\propy.bat" map_automation_pro.py --test-datasets

(--test-datasets answers the "which dataset?" questions from
tools\test_data\preferred_datasets.json; leave it out to be asked.)


Making a new example project
----------------------------

Only for someone with the live project in Nextcloud. The live project is
only read, never changed. Here for e.g. 2026-npl-001, with Git Bash from
the repository folder (STD is the standard CMF's template project):

1. List the files to copy from live in tools/test_data/2026-npl-001.txt
   (paths from the project folder; each shapefile with all its side files).
   Add the project to LOCAL_CHANGES in tools/copy_test_data.py.
2. Copy them:
       python tools/copy_test_data.py 2026-npl-001
3. Copy the layouts, base project, default toolbox and geodatabase from
   the standard CMF, add the output folders and the test marker:
       P=cmf_examples/2026-npl-001
       STD=../default-crash-move-folder/20YYiso3nn/GIS
       mkdir -p $P/GIS/3_Mapping/32_Map_Templates/321_arcpro $P/GIS/6_Pro_Default_Files/MapActionDefault.gdb
       cp $STD/3_Mapping/32_Map_Templates/321_arcpro/*.pagx $STD/3_Mapping/32_Map_Templates/321_arcpro/arcpro_templates_automation.aprx $P/GIS/3_Mapping/32_Map_Templates/321_arcpro/
       cp $STD/6_Pro_Default_Files/Default.tbx $P/GIS/6_Pro_Default_Files/
       find $STD/6_Pro_Default_Files/MapActionDefault.gdb -maxdepth 1 -type f ! -name "*.lock" -exec cp {} $P/GIS/6_Pro_Default_Files/MapActionDefault.gdb/ \;
       mkdir -p $P/GIS/3_Mapping/33_Map_Projects $P/GIS/3_Mapping/34_Map_Products_MapAction
       touch $P/GIS/3_Mapping/33_Map_Projects/.gitkeep $P/GIS/3_Mapping/34_Map_Products_MapAction/.gitkeep
       sed "s/2026-ven-001/2026-npl-001/g" cmf_examples/2026-ven-001/TEST_ENVIRONMENT.txt > $P/TEST_ENVIRONMENT.txt
4. Tidy the base project (PowerShell):
       & "C:\Program Files\ArcGIS\Pro\bin\Python\Scripts\propy.bat" tools\clean_template.py cmf_examples\2026-npl-001
5. Make the symlinks (step 3 above), then zip it for Google Drive:
       python tools/zip_example.py 2026-npl-001
