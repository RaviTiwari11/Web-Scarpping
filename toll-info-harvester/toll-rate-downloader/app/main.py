import sys
from config import ROOT_DIR

sys.path.append(str(ROOT_DIR))
import importlib
from app.etl_flows import check_toll, notify
from pathlib import Path

src_folder = ROOT_DIR / "src"

py_files = list(src_folder.glob("*/*.py"))


def run_toll_check(road_fp: Path) -> None:
    spec = importlib.util.spec_from_file_location(road_fp.stem, road_fp)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    # Access the function and call it
    extractor = getattr(module, "extract_combinations")
    rate_getter = getattr(module, "get_rates")
    random_rate_getter = getattr(module, "get_random_rates")
    transformer = getattr(module, "transform")

    check_toll(extractor, random_rate_getter, rate_getter, transformer, road_fp)


if __name__ == "__main__":
    for i in py_files:
        try:
            # print("YAY we in Docker !!")
            notify({"text": f"Working on {i.stem}"})
            run_toll_check(i)
        except Exception as e:
            notify({"text": f"Error in {i.stem} - {e}"})