from src.backend.sl_journey import find_trip, print_trip_short
from src.errors.journeyError import JourneyError

def _get_pos(latitude:float, longitude:float):
    """
    Gets position of current user, and converts to coordinates.

    Returns:
        [x, y].
    """
    return(["17.525569", "59.566807"])

def get_weather_along_trip(latitude:float, longitude:float):
    """
    Takes the position from the user, and gets a trip to KTH.
    Along each stop, the program also checks what type of weather there will be at that time using a machine learning program.

    args:
        latitude: A float, containing the latitude of the user.
        longitude: A float, containing the longitude of the user.
    
    returns:
        list[dict]: A list of dicts, which are the trip segments.

        Structure:
        [
            {
                "origin": The start of this part of the trip,
                "origin_coords": The coordinates of the origin point,
                "origin_weather": The predicted weather at the origin point (at the departure time),
                "destination": The end of this part of the trip,
                "destination_coords": The coordinates of the destination point,
                "destination_weather": The predicted weather at the destination point (at the arrival time),
                "transport": Which transportation line is used,
                "departure": Time of departure,
                "arrival": Time of arrival,
                "stops": ["Ordered", "array", "of", "stops"]
            },
            ...
        ]
    """
    try:
        sl_trip = find_trip(longitude, latitude)
    except JourneyError:
        raise

    #print_trip_short(sl_trip)
    for leg in sl_trip:
        print(f"Origin coordinates: {leg.get("origin_coords")} | Destination coordinates: {leg.get("destination_coords")}")

        #TODO: Convert coordinates into nearest weather station name.
        #TODO: Filter out unneccesary station names (duplicates) to alleviate API calls

        #TODO: Call SMHI API for data over last week(?) at each station
        #TODO: Call AI program for weather prediction at those points, with the data

        #TODO: Return predicted data.
    return sl_trip


if (__name__ == "__main__"):
    get_weather_along_trip(59.566807, 17.525569)