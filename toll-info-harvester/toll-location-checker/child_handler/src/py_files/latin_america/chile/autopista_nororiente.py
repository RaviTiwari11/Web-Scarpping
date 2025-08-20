import requests

URL = "https://www.autopistanororiente.cl/appservices/calculador_entrances_mac_an.php"


def make_request(params):
    response = requests.get(
        URL,
        params=params,
        timeout=100,
    ).json()

    return response


def get_locations():
    op_res = make_request({"way": "OP", "eje": "AN"})
    po_res = make_request({"way": "PO", "eje": "AN"})

    return "id", [*op_res, *po_res]
