import requests

URL1 = "https://gis.illinoisvirtualtollway.com/arcgis/rest/services/IVT/IllinoisVirtualTollway/MapServer/19/query?f=json&where=1%3D1%20AND%201713245450357%3D1713245450357&returnGeometry=true&spatialRel=esriSpatialRelIntersects&outFields=LABEL%2CGUID%2Cidnum%2CEntryPointsSort&outSR=4326"
URL2 = "https://gis.illinoisvirtualtollway.com/arcgis/rest/services/IVT/IllinoisVirtualTollway/MapServer/18/query?f=json&where=1%3D1%20AND%201713245450358%3D1713245450358&returnGeometry=true&spatialRel=esriSpatialRelIntersects&outFields=LABEL%2CGUID%2Cidnum%2CExitPointsSort&outSR=4326"


def transform(response1, response2):
    merged_response = [*response1["features"], *response2["features"]]
    transformed_response = [
        {**i["attributes"], **i["geometry"]} for i in merged_response
    ]
    for i in transformed_response:
        temp_list = [
            i["idnum"],
            i["GUID"],
            i["LABEL"],
            (i["EntryPointsSort"] if i.get("EntryPointsSort") else i["ExitPointsSort"]),
        ]
        i["id"] = "-".join(map(str, temp_list))
    return transformed_response


def make_request(url):
    response = requests.get(url, timeout=100).json()

    return response


def get_locations():
    response1 = make_request(URL1)
    response2 = make_request(URL2)
    response = transform(response1, response2)
    return "id", response
