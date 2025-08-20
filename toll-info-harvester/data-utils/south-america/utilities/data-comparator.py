import warnings
from pathlib import Path

import pandas as pd

warnings.filterwarnings("ignore")


def get_per_diff(df1, compared_df):
    df1_col_list = df1.columns.to_list()
    compared_df_col_list = compared_df.columns.to_list()

    rate_col_list = df1_col_list[1 : df1_col_list.index("road_name")]
    header_list = []

    header_list.extend(
        compared_df_col_list[0 : compared_df_col_list.index((rate_col_list[0], "self"))]
    )

    for col in rate_col_list:
        if col not in compared_df.columns:
            continue
        header_list.extend([(col, "self"), (col, "other"), (col, "per_diff")])
        compared_df[col, "per_diff"] = round(
            (
                (
                    (compared_df[col, "self"] - compared_df[col, "other"])
                    / abs(compared_df[col, "other"])
                )
                * 100
            ),
            2,
        )

    header_list.extend([i for i in compared_df_col_list if i not in header_list])
    new_columns = pd.MultiIndex.from_tuples(header_list)
    compared_df = compared_df.reindex(columns=new_columns)

    per_diff_df = compared_df.copy()
    cols_to_delete = []
    for i in compared_df_col_list:
        if i[0].endswith("name") or i[0].endswith("update"):
            continue
        if i[1] == "per_diff":
            continue
        cols_to_delete.append(i)
    per_diff_df.drop(cols_to_delete, axis=1, inplace=True)
    return compared_df, per_diff_df


def read_df(path, column_list, sheet_name=0):
    if path.suffix == ".csv":
        df = pd.read_csv(
            path, index_col=column_list, encoding="utf-8-sig", low_memory=False
        ).sort_index()
    else:
        df = pd.read_excel(
            path,
            sheet_name=sheet_name,
            index_col=column_list,
        ).sort_index()
    df.drop(["ogc_fid"], axis=1, inplace=True, errors="ignore")
    return df


def compare(df1, df2, per_diff):
    try:
        added = pd.DataFrame()
        deleted = pd.DataFrame()
        per_diff_df = pd.DataFrame()
        compared_df = df1.compare(df2)

    except Exception:
        added = df1[~df1.index.isin(df2.index)]
        df1.drop(added.index, inplace=True)
        print("Rows added:", len(added))
        # print(added.to_frame(index=False).to_string(index=False))

        deleted = df2[~df2.index.isin(df1.index)]
        df2.drop(deleted.index, inplace=True)
        print("Rows deleted:", len(deleted))
        # print(deleted.to_frame(index=False).to_string(index=False))

        compared_df = df1.compare(df2)

    print("Rows modified:", len(compared_df))
    # print(compared_df)

    i = 0
    if (loc_name, "self") not in compared_df.columns:
        compared_df.insert(i, loc_name, df1[loc_name][compared_df.index])
        i += 1
    if (road_name, "self") not in compared_df.columns:
        compared_df.insert(i, road_name, df1[road_name][compared_df.index])

    if per_diff:
        compared_df, per_diff_df = get_per_diff(df1, compared_df)

    return added, deleted, compared_df, per_diff_df


def run_compare(date_new, date_old, column_list, per_diff, file):
    print(f"\nComparing for: {file.replace('-latin-america','')}")

    folder = Path(
        Path.home(), "Google Drive", "Shared drives", "data-latin-america", "02-final"
    ).resolve()

    path1 = Path(folder, date_new, f"{file}.csv")  # new path
    path2 = Path(folder, "00-archive", date_old, f"{file}.csv")  # old path

    df1 = read_df(path1, column_list, sheet_name=0)
    df2 = read_df(path2, column_list, sheet_name=0)
    added, deleted, compared_df, per_diff_df = compare(df1, df2, per_diff)

    output_folder = Path(
        folder, date_new, "compare", file.replace("-latin-america", "")
    )
    output_folder.mkdir(parents=True, exist_ok=True)

    if not added.empty:
        added.to_csv(Path(output_folder, "added.csv"), encoding="utf-8-sig")
    if not deleted.empty:
        deleted.to_csv(Path(output_folder, "deleted.csv"), encoding="utf-8-sig")
    if not compared_df.empty:
        compared_df.to_csv(Path(output_folder, "modified.csv"), encoding="utf-8-sig")
    if not per_diff_df.empty:
        per_diff_df.to_csv(
            Path(output_folder, "percentage-diff.csv"), encoding="utf-8-sig"
        )


def clear_all():
    folder = Path("compare")
    files = sorted(folder.rglob("*"), reverse=True)
    for file in files:
        if file.is_file():
            file.unlink()
        if file.is_dir():
            file.rmdir()
        print(f"Deleted: {file}")


def main():
    run_compare(
        date_new=toll_data_new,
        date_old=toll_data_old,
        column_list=toll_data_col,
        per_diff=True,
        file="toll-data-latin-america",
    )
    run_compare(
        date_new=geofence_new,
        date_old=geofence_old,
        column_list=geofence_col,
        per_diff=False,
        file="geo-fence-latin-america",
    )


if __name__ == "__main__":
    toll_data_col = [1, 2, 3, 4, 5, 6]
    toll_data_new = "2024-04-10"
    toll_data_old = "2024-04-02"

    geofence_col = [1]
    geofence_new = "2024-02-06"
    geofence_old = "2024-01-24"

    loc_name = "toll_loc_name"
    road_name = "road_name"

    clear_all()
    main()
