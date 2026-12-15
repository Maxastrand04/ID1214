from sl_journey import find_trip, print_trip_short

def _get_pos(position):
    """
    Gets position of current user, and converts to coordinates.

    Returns:
        [x, y].
    """
    return(["17.525569", "59.566807"])

def get_weather_along_trip(position: str):
    coords = _get_pos(position)
    sl_trip = find_trip(coords[0], coords[1])

    #print_trip_short(sl_trip)
    for leg in sl_trip:
        print(f"Origin coordinates: {leg.get("origin_coords")} | Destination coordinates: {leg.get("destination_coords")}")


if (__name__ == "__main__"):
    get_weather_along_trip("NULL")