import requests

TURNPIKES = "https://ppentapi.pikepass.com/api/sharedlookuppublic/turnpike"
VEHICLES = "https://ppentapi.pikepass.com/api/sharedlookuppublic/turnpikes/{turnpike_id}/rateclasses"
RATES = "https://ppentapi.pikepass.com/api/sharedlookuppublic/turnpikes/{turnpike_id}/class/{vehicle_class}/tollrates"


def make_request(url):
    response = requests.get(
        url,
        timeout=100,
    ).json()

    return response


def get_locations():
    locations = []

    turnpikes = make_request(TURNPIKES)
    for turnpike in turnpikes:
        vehicles = make_request(VEHICLES.format(turnpike_id=turnpike["key"]))
        for vehicle in vehicles:
            rates = make_request(
                RATES.format(turnpike_id=turnpike["key"], vehicle_class=vehicle["key"])
            )
            for rate in rates:
                locations.append(
                    {
                        "turnpike_id": turnpike["key"],
                        "turnpike_name": turnpike["value"],
                        "vehicle_class": vehicle["key"],
                        "vehicle_name": vehicle["value"],
                        **rate,
                    }
                )

    return None, locations
