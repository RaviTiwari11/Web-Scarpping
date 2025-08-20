"""It summarizes toll data"""

import time
import warnings
from datetime import datetime, timedelta
from pathlib import Path
from platform import system

import pandas as pd


def create_archive(input_path):
    folder = datetime.now().strftime("%Y-%m-%d")
    path = Path(input_path.parent / "00-archive" / folder)
    path.mkdir(exist_ok=True)
    output_path = Path(path / input_path.name)

    df = pd.read_csv(input_path, encoding="utf-8-sig")
    df.to_csv(output_path, index=False, encoding="utf-8-sig")


def tag_transponder_replacement(output_path):
    df = pd.read_csv(output_path, encoding="utf-8-sig")
    path = Path(__file__).resolve().parent / TRANSPONDER_FILE

    input_df = pd.read_excel(path, sheet_name="Input")
    output_df = pd.read_excel(path, sheet_name="Output")

    tag_name_df = input_df.loc[(input_df["region"] == "latin_america")]
    tag_id_df = output_df.loc[(output_df["region"] == "latin_america")]

    df["tag_primary_names"].replace(
        to_replace=tag_name_df["tagPrimary"].tolist(),
        value=tag_id_df["tagPrimary"].tolist(),
        inplace=True,
    )
    df["tag_secondary_names"].replace(
        to_replace=tag_name_df["tagSecondary"].tolist(),
        value=tag_id_df["tagSecondary"].tolist(),
        inplace=True,
    )

    df.to_csv(output_path, index=False, encoding="utf-8-sig")


def beautify_data(output_path):
    df = pd.read_csv(output_path, encoding="utf-8-sig")
    df = df.applymap(lambda x: x.strip() if isinstance(x, str) else x)

    weekdays = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
        "N/A",
    ]
    weeknums = [1, 2, 3, 4, 5, 6, 7, -1]
    df.replace(to_replace=weekdays, value=weeknums, inplace=True)

    convert_dict = {
        "toll_loc_id_start": int,
        "toll_loc_id_end": int,
        "start_day": int,
        "end_day": int,
        "has_weight_tolls": int,
        "is_toll_estimated": int,
    }
    df = df.astype(convert_dict)

    def convert_num(i):
        if isinstance(i, str):
            return round(float(i.replace(",", "")), 2)
        return round(i, 2)

    df.iloc[:, 7:87] = df.iloc[:, 7:87].applymap(convert_num)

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
    elif path.suffix == ".xlsm":
        temp_df = pd.read_excel(path, sheet_name=0)
    elif path.suffix == ".xlsb":
        temp_df = pd.read_excel(path, sheet_name=0, engine="pyxlsb")

    df = pd.DataFrame(data=temp_df, columns=header_list)
    df = df.dropna(axis=0, how="any")

    return df


def check_paths(path_list):
    newline = "\n"
    countries = sorted([i.parts[-4] for i in path_list])
    if len(countries) != len(set(countries)):
        dupli_countries = [i for i in set(countries) if countries.count(i) > 1]
        dupli_sheets = [i for i in path_list if i.parts[-4] in dupli_countries]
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
    if path.parent.parent.name != "02-toll-data":
        return False
    if path.parent.name != path.stem:
        return False
    if path.suffix not in [".csv", ".xlsm", ".xlsb"]:
        return False
    return True


def individual_country(country, filename):
    folder = Path(DRIVE / country / "02-toll-data")
    output_path = Path(folder / "01-summary" / filename)

    file_list = sorted(folder.rglob("*"))
    path_list = sorted(filter(filter_path, file_list))

    header = Path(__file__).resolve().parent / HEADER_FILE
    header_df = pd.read_csv(header, encoding="utf-8-sig")
    header_list = header_df["TollData"].dropna().to_list()

    df = pd.DataFrame(columns=header_list)
    df.to_csv(output_path, index=False, encoding="utf-8-sig")

    for path in path_list:
        df = read_files(path, header_list)
        write_files(df, output_path)
        print(f"{path.relative_to(DRIVE)} -- {len(df)}")
        if df.empty:
            exception = f"Empty DataFrame:\n{path}"
            raise Exception(exception)

    # tag_transponder_replacement(output_path)
    beautify_data(output_path)
    create_archive(output_path)


def whole_drive(expression, filename):
    path_list = sorted(DRIVE.rglob(expression))
    check_paths(path_list)

    path = Path(DRIVE / "02-final" / datetime.now().strftime("%Y-%m-%d"))
    path.mkdir(exist_ok=True)
    output_path = Path(path / filename)

    header = Path(__file__).resolve().parent / HEADER_FILE
    header_df = pd.read_csv(header, encoding="utf-8-sig")
    header_list = header_df["TollData"].dropna().to_list()

    df = pd.DataFrame(columns=header_list)
    df.to_csv(output_path, index=False, encoding="utf-8-sig")

    for path in path_list:
        df = read_files(path, header_list)
        write_files(df, output_path)
        print(f"{path.relative_to(DRIVE)} -- {len(df)}")
        if df.empty:
            exception = f"Empty DataFrame:\n{path}"
            raise Exception(exception)

    tag_transponder_replacement(output_path)
    beautify_data(output_path)


def every_country():
    country_dict = {
        # "a-01-argentina": "toll-data-argentina.csv",
        # "a-01-bolivia": "toll-data-bolivia.csv",
        # "a-01-brazil": "toll-data-brazil.csv",
        # "a-01-chile": "toll-data-chile.csv",
        # "a-01-colombia": "toll-data-colombia.csv",
        # "a-01-ecuador": "toll-data-ecuador.csv",
        # "a-01-guyana": "toll-data-guyana.csv",
        # "a-01-paraguay": "toll-data-paraguay.csv",
        # "a-01-peru": "toll-data-peru.csv",
        # "a-01-uruguay": "toll-data-uruguay.csv",
        # "a-01-venezuela": "toll-data-venezuela.csv",
    }
    for country, filename in country_dict.items():
        individual_country(country, filename)


def get_drive(region):
    if system() == "Darwin":
        return Path(Path.home(), "Google Drive", "Shared drives", region).resolve()
    return Path(r"G:\Shared drives", region)


def main():
    # country = "a-01-colombia"
    # filename = "toll-data-colombia.csv"
    # individual_country(country, filename)

    expression = "a-01-*/02-toll-data/01-summary/toll-data-*.csv"
    filename = "toll-data-latin-america.csv"
    whole_drive(expression, filename)

    return


if __name__ == "__main__":
    start = time.time()

    REGION = "data-latin-america"
    DRIVE = get_drive(REGION)
    TRANSPONDER_FILE = "transponder-input-updated.xlsx"
    HEADER_FILE = "headers.csv"

    warnings.filterwarnings("ignore")
    main()
    print(timedelta(seconds=round(time.time() - start)))
