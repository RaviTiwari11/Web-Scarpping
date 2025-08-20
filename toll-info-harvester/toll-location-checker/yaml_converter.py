from pathlib import Path

import yaml

folder = Path("child_handler/src/py_files")
file_list = list(folder.rglob("*.py"))

config_list = []
for idx, py_files in enumerate(file_list, 1):
    temp_list = [i.stem for i in py_files.parents]
    config_dict = {
        "id": idx,
        "region": temp_list[-5],
        "country": temp_list[-6],
    }
    if len(temp_list) == 7:
        config_dict["state"] = temp_list[0]
    config_dict["script"] = py_files.stem
    config_list.append(config_dict)

with open("config.yml", "w", encoding="utf-8-sig") as f:
    yaml.safe_dump(config_list, f, sort_keys=False, allow_unicode=True)
