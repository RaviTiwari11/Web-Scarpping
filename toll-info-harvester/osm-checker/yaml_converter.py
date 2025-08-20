import pandas as pd
import yaml

INPUT = "parent_handler/country-list.csv"
OUTPUT = "parent_handler/config.yml"


def get_yaml_from_csv():
    df = pd.read_csv(INPUT, encoding="utf-8-sig")

    # df["osm_query"] = df["country"]
    df["s3_root"] = df["region"].apply(lambda x: f"osm-checker-data/{x}")
    df["gsheet_title"] = "osm-checker-logs"
    df["gsheet_name"] = "logs"

    df_list = df.to_dict(orient="records")
    df_dropped = []
    for i in df_list:
        temp_dict = {k: v for k, v in i.items() if v is not None}
        df_dropped.append(temp_dict)

    with open(OUTPUT, "w", encoding="utf-8-sig") as f:
        yaml.safe_dump(df_dropped, f, sort_keys=False, allow_unicode=True)


get_yaml_from_csv()
