import requests

URL = "https://web.costaneranorte.cl/appservices/calculador_entrances_mac.php"


def make_request(params):
    response = requests.get(
        URL,
        params=params,
        timeout=100,
    ).json()

    return response


def get_locations():
    op_kdy_res = make_request({"way": "OP", "eje": "KDY"})
    op_cn1_res = make_request({"way": "OP", "eje": "CN1"})
    op_cn2_res = make_request({"way": "OP", "eje": "CN2"})
    po_kdy_res = make_request({"way": "PO", "eje": "KDY"})
    po_cn1_res = make_request({"way": "PO", "eje": "CN1"})
    po_cn2_res = make_request({"way": "PO", "eje": "CN2"})

    return "id", [
        *op_kdy_res,
        *op_cn1_res,
        *op_cn2_res,
        *po_kdy_res,
        *po_cn1_res,
        *po_cn2_res,
    ]
