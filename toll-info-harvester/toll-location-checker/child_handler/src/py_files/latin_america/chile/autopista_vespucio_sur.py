import requests

URL = "https://www.vespuciosur.cl/appservices/calculador_entrances_mac_vs.php"


def make_request(params):
    response = requests.get(
        URL,
        params=params,
        timeout=100,
    ).json()

    return response


def get_locations():
    op_res = make_request({"way": "OP", "eje": "VS"})
    po_res = make_request({"way": "PO", "eje": "VS"})

    return "id", [*op_res, *po_res]
