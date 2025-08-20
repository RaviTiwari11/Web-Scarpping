import requests

URL = "https://sigi.pu.go.id/portalpupr/rest/services/sigi_postgis/ast_bpjt_gerbangtol_v3/FeatureServer/0/query?where=1=1&outfields=*&returngeometry=true&orderByFields=objectid%20ASC&resultOffset=0&resultRecordCount=1000&f=json"


def transform(features):
    exclusion = [
        "objectid",
        "uid",
        "created",
        "updated",
        "last_sync",
    ]

    feature_list = [{**i["attributes"], **i["geometry"]} for i in features]
    feature_list = [
        {k: v for k, v in i.items() if k not in exclusion} for i in feature_list
    ]
    return feature_list


def get_locations():
    response = requests.get(URL, timeout=100).json()
    feature_list = transform(response["features"])
    return None, feature_list
