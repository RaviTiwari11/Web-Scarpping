"""It summarizes geofence data"""

from datetime import datetime
from pathlib import Path
from platform import system

import pandas as pd


def beautify_data(output_path):
    df = pd.read_csv(output_path, encoding="utf-8-sig")
    df = df.applymap(lambda x: x.strip() if isinstance(x, str) else x)
    df["ogc_fid"] = range(1, len(df) + 1)
    df["start_day"] = 1
    df["start_time"] = "00:00:00"
    df["end_day"] = 7
    df["end_time"] = "23:59:59"
    df["has_close_time"] = 0

    if df.isnull().values.any():
        exception = f"Found Null values:\n{output_path}"
        raise Exception(exception)

    df.to_csv(output_path, index=False, encoding="utf-8-sig")
    print(f"\nDone {output_path.stem} -- {len(df)}")
    print(f"File created: {output_path.relative_to(DRIVE)}")


def write_files(df, output_path):
    df.to_csv(output_path, mode="a", index=False, encoding="utf-8-sig", header=False)


def read_files(path, header_list):
    if path.suffix == ".csv":
        temp_df = pd.read_csv(path, encoding="utf-8-sig")
    df = pd.DataFrame(data=temp_df, columns=header_list)
    return df


def check_paths(path_list):
    newline = "\n"
    countries = sorted([i.parts[-5] for i in path_list])
    if len(countries) != len(set(countries)):
        dupli_countries = [i for i in set(countries) if countries.count(i) > 1]
        dupli_sheets = [i for i in path_list if i.parts[-5] in dupli_countries]
        exception = (
            f"Found more than 1 sheets in following countries\n"
            f"Countries: "
            f"{', '.join(str(i) for i in dupli_countries)}\n"
            f"Sheets:\n"
            f"{newline.join(str(i) for i in dupli_sheets)}"
        )
        raise Exception(exception)
    if len(countries) != 11:
        exception = (
            f"Missing {11-len(countries)} files\n"
            f"Found files in:\n"
            f"{newline.join(i for i in countries)}"
        )
        raise Exception(exception)


def filter_path(path):
    if "archive" in str(path).lower():
        return False
    if not path.is_file():
        return False
    if path.parent.parent.name != "linestring":
        return False
    if path.parent.name != path.stem:
        return False
    if path.suffix != ".csv":
        return False
    return True


def summarize(expression, filename):
    file_list = sorted(DRIVE.rglob(expression))
    path_list = sorted(filter(filter_path, file_list))
    check_paths(path_list)

    path = Path(DRIVE / "02-final" / datetime.now().strftime("%Y-%m-%d"))
    path.mkdir(exist_ok=True)
    output_path = Path(path / filename)

    header = Path(__file__).resolve().parent / "headers.csv"
    header_df = pd.read_csv(header, encoding="utf-8-sig")
    header_list = header_df["GeoFence"].dropna().to_list()

    df = pd.DataFrame(columns=header_list)
    df.to_csv(output_path, index=False, encoding="utf-8-sig")

    for path in path_list:
        df = read_files(path, header_list)
        write_files(df, output_path)
        print(f"{path.relative_to(DRIVE)} -- {len(df)}")
        if df.empty:
            exception = f"Empty DataFrame:\n{path}"
            raise Exception(exception)

    beautify_data(output_path)


def get_drive(region):
    if system() == "Darwin":
        return Path(Path.home(), "Google Drive", "Shared drives", region).resolve()
    return Path(r"G:\Shared drives", region)


def main():
    expression = "a-01-*/00-live-maps/linestring/linestring-*/linestring-*.csv"
    filename = "geo-fence-latin-america.csv"
    summarize(expression, filename)


if __name__ == "__main__":
    REGION = "data-latin-america"
    DRIVE = get_drive(REGION)
    main()
