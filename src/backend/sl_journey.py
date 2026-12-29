import requests
import json
from src.errors.journeyError import JourneyError

endpoint = "https://journeyplanner.integration.sl.se/v2"

def _find_stop(coordinates: str):
    """
    Uses coordinates to look up the closest stop.

    args:
        coordinates: The coordinates of the user, formatted like <x>:<y>

    returns:
    """
    url = f"{endpoint}/stop-finder"
    params = {
        "name_sf": f"{coordinates}:WGS84[dd.ddddd]",
        "type_sf": "coord",
        "any_obj_filter_sf": 2
    }
    response = requests.get(url, params=params)
    response.raise_for_status()
    return response.json()

def _get_journey(origin: str, destination: str, time: str="0800"):
    """
    Fetches an SL journey between two geological points.
    
    args:
        origin: The starting point coordinates
        destination: The end point
        time: the time to arrive by. used to get earlier trips if needed.
    
    returns:

    """
    url = f"{endpoint}/trips"
    params = {
        "type_origin": "coord",
        "name_origin": f"{origin}:WGS84[dd.ddddd]",
        "type_destination": "any",
        "name_destination": f"{destination}",
        "calc_number_of_trips": 3,
        "gen_c": False,
        "itd_time": time,
        "itd_arrival_departure": "arr"
    }
    response = requests.get(url, params=params)
    response.raise_for_status()
    data = response.json()
    #print(json.dumps(data, indent=4))
    return data

def _parse_journey_json(data):
    journey_list = data.get("journeys")
    if not journey_list:
        raise JourneyError(f"No SL Journeys were returned for the given coordinates. Unknown error occured, likely a problem with the SL endpoint.", html_status=500)
    journeys = []
    for journey_id, journey in enumerate(journey_list):
        legs = []
        for leg_id, leg in enumerate(journey.get("legs")):
            tp = leg.get("transportation").get("name")
            if tp is None:
                tp = "Walk"
            leg_data = {
                "origin": leg.get("origin").get("name"),
                "origin_coords": leg.get("origin").get("coord"),
                "destination": leg.get("destination").get("name"),
                "destination_coords": leg.get("destination").get("coord"),
                "transport": tp,
                "departure": leg.get("origin").get("departureTimeEstimated"),
                "arrival": leg.get("destination").get("arrivalTimeEstimated"),
                "stops": []
            }
            if (leg.get("stopSequence") != []):
                for stop_id, stop in enumerate(leg.get("stopSequence")):
                    leg_data["stops"].append(stop)
            legs.append(leg_data)
        journeys.append(legs)

    return journeys

def print_trip(trip):
    """
    Prints out one full trip.
    """
    for leg in trip:
        departure = leg.get("departure").split("T")
        arrival = leg.get("arrival").split("T")
        print(f"Transport: {leg.get("transport")}")
        print(f"Origin: {leg.get("origin")} | {departure[0]} {departure[1].split("Z")[0]}")
        for stop_id, stop in enumerate(leg.get("stops")):
            print(f"    Stop #{stop_id}: {stop}")
        print(f"Destination: {leg.get("destination")} | {arrival[0]} {arrival[1].split("Z")[0]}")
        print("--------------------------------------------------------------------------")


def print_trip_short(trip):
    """
    Prints out one full trip.
    """
    for leg in trip:
        departure = leg.get("departure").split("T")
        arrival = leg.get("arrival").split("T")
        print(f"Transport: {leg.get("transport")}")
        print(f"Origin: {leg.get("origin")} | {departure[0]} {departure[1].split("Z")[0]}")
        print(f"Destination: {leg.get("destination")} | {arrival[0]} {arrival[1].split("Z")[0]}")
        print("--------------------------------------------------------------------------")

def print_trip_summary(trip):
    """
    Prints out one trip as a summary.
    """
    departure = trip[0].get("departure").split("T")
    arrival = trip[-1].get("arrival").split("T")
    print(f"Origin: {trip[0].get("origin")} | {departure[0]} {departure[1].split("Z")[0]}")
    print(f"Destination: {trip[-1].get("destination")} | {arrival[0]} {arrival[1].split("Z")[0]}")

def _check_journeys(x_coordinate, y_coordinate, time="0800"):
    journeys = _parse_journey_json(_get_journey(f"{x_coordinate}:{y_coordinate}", "9091001001009600", time)) #9091001001009600 => Östra Stations ID
    candidate = -1
    best_time = -1
    for i, journey in enumerate(journeys):
        arrival = journey[-1].get("arrival").split("T")[1].split("Z")[0]
        arrival_time = int(arrival.replace(":", ""))
        if (arrival_time < 80000):
            if (candidate == -1 or best_time < arrival_time):
                candidate = i
                best_time = arrival_time
    if (candidate != -1 and best_time < 80000):
        #s = f"{best_time:06d}"
        #timestring = f"{s[:2]}:{s[2:4]}:{s[4:]}"
        #print(f"Trip {candidate} has been selected, with an arrival time of {timestring}")
        #print(f"Selected trip:")
        #print_trip_summary(journeys[candidate])
        return({"result": journeys[candidate]})
    else:
        return({"result": "NULL"})

def find_trip(x_coordinate: str, y_coordinate: str):
    """
    Finds the best SL trip from given coordinates to Östra Station, the closest station to KTH.

    args:
        x_coordinate: The x WGS84 coordinate of the origin point. Values between 17.20 and 19.35 are accepted.
        y_coordinate: The y WGS84 coordinate of the origin point. Values between 58.74 and 60.25 are accepted.
    
        
    returns:
        list[dict]: A list of dicts, which are the trip segments.

        Structure:
        [
            {
                "origin": The start of this part of the trip,
                "origin_coords": The coordinates of the origin point,
                "destination": The end of this part of the trip,
                "destination_coords": The coordinates of the destination point,
                "transport": Which transportation line is used,
                "departure": Time of departure,
                "arrival": Time of arrival,
                "stops": ["Ordered", "array", "of", "stops"]
            },
            ...
        ]
    """

    try:
        x = float(x_coordinate)
        y = float(y_coordinate)
        if (x < 17.1 or x > 19.6): raise JourneyError(f"X coordinate {x} outside of bounding box", html_status=400)
        if (y < 58.6 or y > 60.3): raise JourneyError(f"Y coordinate {y} outside of bounding box", html_status=400)
        nearest_stop = _find_stop(f"{x}:{y}")
        if nearest_stop.get("locations")[0].get("name") == "$UNKNOWN_POINT$":
            raise JourneyError(f"Coordinates are outside of SL zone, SL could not correlate coordinates ({x}:{y}) to a valid place.", html_status=400)

        journey = _check_journeys(x_coordinate, y_coordinate).get("result")
        if (journey == "NULL"):
            print(f"WARN: No trips found earlier than 08:00. Trying earlier trips...")
            for i in range(1, 17):
                total_minutes = (8 * 60) - (i * 30)
                h, m = divmod(total_minutes, 60)
                t_str = f"{h:02d}{m:02d}"
                journey = _check_journeys(x_coordinate, y_coordinate, t_str).get("result")
                if (journey != "NULL"):
                    print(f"WARN: No trips found earlier than {t_str}. Trying earlier trips...")
                    break
        if (journey == "NULL"):
            raise JourneyError("No available trip found that will arrive before 08:00", html_status=500)
        print_trip_short(journey)
        return(journey)
    except JourneyError:
            #print(f"Error occured while fetching SL trip from Long {x_coordinate}: Lat{y_coordinate}: [{e}]")
            raise



if __name__ == "__main__":
    find_trip("17.525569", "59.566807")