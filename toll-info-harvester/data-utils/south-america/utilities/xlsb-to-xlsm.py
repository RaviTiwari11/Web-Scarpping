from pathlib import Path

import pandas as pd

drive = Path(
    "/Users/acharya-parshu/Library/CloudStorage/GoogleDrive-parshuca@mapup.ai/Shared drives",
    "data-europe",
    "albania",
    "02-toll-data",
)


def filter_path(path):
    if not path.is_file():
        return False
    if "archive" in str(path).lower():
        return False
    if "summary" in str(path).lower():
        return False
    if "tolls&maps" in str(path).lower():
        return False
    if "precalculated" in str(path).lower():
        return False
    if "02-toll-data" not in str(path).lower():
        return False
    if path.suffix not in [".xlsm", ".xlsb"]:
        return False
    return True


file_list = sorted(drive.rglob("*"))
path_list = sorted(filter(filter_path, file_list))
df = pd.DataFrame(columns=["country", "path", "filename", "ext", "parent"])
for path in path_list:
    country = path.parts[8]
    filename = path.name
    ext = path.suffix
    df.loc[len(df)] = [country, path.parent, filename, ext, path.parent.name]
df.to_csv("europe.csv", index=False, encoding="utf-8-sig")

country_list = sorted(
    [
        x
        for x in drive.iterdir()
        if x.is_dir() and (not x.name.startswith("0")) and x.name != "LEZ"
    ]
)
for country in country_list:
    print(country.name.capitalize())
    print(sorted([x.name for x in country.iterdir() if x.is_dir()]))
    print()
print(*country_list, sep="\n")
print(len(country_list))
