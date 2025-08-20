import requests

URL = "https://map.hak.hr/api/rest/3.3/poi/bounds/?ll1=36.66117988695929,7.478602168171193&ll2=51.297502722149744,23.826258418171477&catids=1850&iconSize=mid&zoomLevel=6&token=6d230bddaf3fbc&output=json"


def get_locations():
    headers = {
        "referer": "https://map.hak.hr/?lang=hr&s=mireo;roadmap;mid;I;6;2;0;;1&z=6&c=44.43518060725893,15.652430293170369&cats=1850",
    }

    response = requests.get(URL, headers=headers, timeout=100).json()
    return "PoiID", response
