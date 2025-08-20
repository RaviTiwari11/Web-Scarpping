import ast

import pandas as pd
import requests
import yaml

INPUT = "/Users/acharya-parshu/Downloads/latin_america_config.yml"
OUTPUT = "output1.csv"


def get_csv_from_yaml():
    with open(INPUT, encoding="utf-8-sig") as f:
        data = yaml.safe_load(f)

    df = pd.DataFrame(data)

    # def remove_url(x):
    #     if not pd.isna(x):
    #         if "base_url" in x.keys():
    #             x.pop("base_url")
    #         return x
    #     return x

    # df["extractor_kwargs"] = df["extractor_kwargs"].apply(remove_url)
    # df["request_type"] = "GET"
    # df["url_params"] = df[["base_url", "base_url_kwargs", "request_type"]].apply(
    #     lambda x: (
    #         {
    #             "url": x["base_url"],
    #             "request_type": x["request_type"],
    #             "kwargs": x["base_url_kwargs"],
    #         }
    #         if not pd.isna(x["base_url_kwargs"])
    #         else {
    #             "url": x["base_url"],
    #             "request_type": x["request_type"],
    #         }
    #     ),
    #     axis=1,
    # )
    # df["extractor_params"] = df[["extractor_type", "extractor_kwargs"]].apply(
    #     lambda x: (
    #         {"type": x["extractor_type"], "kwargs": x["extractor_kwargs"]}
    #         if not pd.isna(x["extractor_kwargs"])
    #         else {
    #             "type": x["extractor_type"],
    #         }
    #     ),
    #     axis=1,
    # )
    # df["transformer_params"] = df[["transformer_type", "transformer_kwargs"]].apply(
    #     lambda x: (
    #         {
    #             "type": x["transformer_type"],
    #             "kwargs": x["transformer_kwargs"],
    #         }
    #         if not pd.isna(x["transformer_kwargs"])
    #         else {
    #             "type": x["transformer_type"],
    #         }
    #     ),
    #     axis=1,
    # )
    # df["loader_params"] = df[["loader_type", "loader_ext"]].apply(
    #     lambda x: {
    #         "type": x["loader_type"],
    #         "ext": x["loader_ext"],
    #     },
    #     axis=1,
    # )

    df.to_csv(OUTPUT, index=False)


def get_yaml_from_csv():
    df = pd.read_csv(INPUT, encoding="utf-8-sig")

    # df.fillna("{}", inplace=True)
    df["loader_params"] = df["loader_params"].apply(
        lambda x: ast.literal_eval(x) if ast.literal_eval(x) else None
    )
    df["transformer_params"] = df["transformer_params"].apply(
        lambda x: ast.literal_eval(x) if ast.literal_eval(x) else None
    )
    df["extractor_params"] = df["extractor_params"].apply(
        lambda x: ast.literal_eval(x) if ast.literal_eval(x) else None
    )
    df["url_params"] = df["url_params"].apply(
        lambda x: ast.literal_eval(x) if ast.literal_eval(x) else None
    )

    df_list = df.to_dict(orient="records")
    df_dropped = []
    for i in df_list:
        temp_dict = {k: v for k, v in i.items() if v is not None}
        df_dropped.append(temp_dict)

    with open(OUTPUT, "w", encoding="utf-8-sig") as f:
        yaml.safe_dump(df_dropped, f, sort_keys=False, allow_unicode=True)


get_csv_from_yaml()
