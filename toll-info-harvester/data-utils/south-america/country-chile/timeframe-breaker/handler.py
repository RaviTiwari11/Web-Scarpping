import datetime
from pathlib import Path

import pandas as pd


def is_subset(timeframe1, timeframe2):
    start1, end1 = timeframe1.split("-")
    start2, end2 = timeframe2.split("-")

    start1_time = datetime.datetime.strptime(start1, "%H:%M")
    end1_time = datetime.datetime.strptime(end1, "%H:%M")

    start2_time = datetime.datetime.strptime(start2, "%H:%M")
    end2_time = datetime.datetime.strptime(end2, "%H:%M")

    if start1_time > end1_time or start2_time > end2_time:
        return False

    if start1_time >= start2_time and end1_time <= end2_time:
        return True

    return False


def main():
    df_timeframe = pd.read_csv(
        Path(__file__).resolve().parent / "timeframes.csv",
        encoding="utf-8-sig",
    )
    df_input = pd.read_csv(
        Path(__file__).resolve().parent / "input.csv",
        encoding="utf-8-sig",
    )
    df_output = pd.DataFrame(
        columns=["loc_id", "start_time", "end_time", "interval", "category"]
    )
    # df_input = df_input.iloc[0:1]

    for _, row in df_input.iterrows():
        for _, row1 in df_timeframe.iterrows():
            timeframe1 = row1.interval
            for col, value in row.iteritems():
                if col == "loc_id":
                    continue
                timeframe2 = value
                if pd.isna(timeframe2):
                    continue
                if is_subset(timeframe1, timeframe2):
                    df_output.loc[len(df_output)] = [
                        row.loc_id,
                        row1.start_time,
                        row1.end_time,
                        row1.interval,
                        col,
                    ]
                    break
            else:
                df_output.loc[len(df_output)] = [
                    row.loc_id,
                    row1.start_time,
                    row1.end_time,
                    row1.interval,
                    -1,
                ]

    df_output.to_csv(
        Path(__file__).resolve().parent / "output.csv",
        index=False,
        encoding="utf-8-sig",
    )


if __name__ == "__main__":
    main()
