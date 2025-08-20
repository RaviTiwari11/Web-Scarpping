# -*- coding: utf-8 -*-
"""
Created on Fri Mar  4 15:27:46 2022

@author: prashansa
"""

import pandas as pd

url_roads = [
    "iirsa-sur-t1",
    "iirsa-sur-t3",
    "iirsa-sur-t4",
    "iirsa-sur-t5",
    "iirsa-norte",
    "buenos-aires-canchaque",
    "mocupe-cayalti-oyotun",
    "autopista-del-sol",
    "longitudinal-sierra-tramo-2",
    "red-vial-4",
    "red-vial-5",
    "dv-quilca-la-concordia",
    "iirsa-centro-t2",
    "red-vial-6",
]

for road in url_roads:
    url = "https://www.ositran.gob.pe/anterior/carreteras/" + road
    df = pd.read_html(url, match="EJES", encoding="utf-8")
    df[0].to_csv(
        "C:/Users/prash/OneDrive/Desktop/table_ositran.csv",
        encoding="utf-8-sig",
        mode="a",
        index_label=road,
        index=False,
    )
