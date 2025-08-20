import csv
import os

mydir = r"G:\Shared drives\a_01_latin_america"
filelist = []
# exclude = set(['macro','$RECYCLE.BIN','Tolls&Maps','Maps&Tolls','Archive', 'Tolls', '01_ProjectManagement', '07_MPG', '00_Maps', '00_ProjectManagement', 'a_00_ProjectManagement',
# 'Macros', 'macros', 'FuelEfficiency', 'toUploadDB', '00_Live_Maps', 'a_00_LiveMap'])
exclude = set(
    [
        "a_00_project_management",
        "a_02_final",
        "a_03_macros",
        "00_archive",
        "01_live_maps",
        "00_summary",
        "archive",
        "Archive",
        "01_tolls&maps",
        "02_expired_concess",
        "03_python_scripts",
    ]
)
for path, subdirs, files in os.walk(mydir):
    subdirs[:] = [d for d in subdirs if d not in exclude]
    for file in files:
        if (file.endswith(".xlsb") or file.endswith(".xlsm")) and os.path.basename(
            path
        ) == file.split(".")[0]:
            filelist.append(os.path.join(path, file))
number_of_files = len(filelist)
print(number_of_files)


with open("path_file.csv", "w", newline="") as file:
    writer = csv.writer(file)
    for f in filelist:
        writer.writerow([f])
