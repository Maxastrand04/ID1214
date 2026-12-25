from src.backend.sl_journey import find_trip, print_trip_short
from src.errors.journeyError import JourneyError
from src.ml.dataclass import ForecastRequest
from src.ml.forecast import Forecaster, ForecastRequest
from src.backend.smhi_connection import get_weather_at_position

def _get_pos(latitude:float, longitude:float):
    """
    UNUSED!
    Gets position of current user, and converts to coordinates.

    Returns:
        [x, y].
    """
    return([longitude, latitude])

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
    coord_list = []
    for leg in sl_trip:
        origin_coords = leg.get("origin_coords")
        destination_coords = leg.get("destination_coords")
        #print(f"Origin coordinates: {origin_coords} | Destination coordinates: {destination_coords}")
        coord_list.append(origin_coords)
        coord_list.append(destination_coords)

    #for a, coord_a in enumerate(coord_list):
    #    for b, coord_b in enumerate(coord_list):
    #        if (a != b and coord_a == coord_b):
    #            coord_list.remove(coord_a)


    #TODO: Call SMHI API for data over last week(?) at each station
    weather_data = {}
    for i, coord in enumerate(coord_list):
        weather_data[i] = get_weather_at_position(coord[0], coord[1], period="latest-months") #0 is lat, 1 is long.

    print(f"Data for weather successfully gotten: {weather_data}")

    #TODO: Call AI program for weather prediction at those points, with the data
    forecast = {}
    for i, d in enumerate(weather_data):
        fc_request = ForecastRequest(
            target_time="",
            temperature=d.get("temperature"),
            precipitation=d.get("precipitation"),
            wind_speed=d.get("wind_speed"),
            sunshine=d.get("sunshine"),
            pressure=d.get("pressure"),
            wind_direction=d.get("wind_direction"),
            humidity=d.get("humidity"),
            irradiance=d.get("irradiance"),
        )

        fc = Forecaster()
        print(f"Forecasting for index {i}...")
        forecast[i] = fc.predict(fc_request)

    #TODO: Return predicted data, not just the SL trip.
    for i, leg in enumerate(sl_trip):
        leg["origin_forecast"] = forecast[i * 2]
        leg["destination_forecast"] = forecast[(i * 2) + 1]

    return sl_trip


if (__name__ == "__main__"):
    trip = get_weather_along_trip(59.566807, 17.525569)
    print(trip)
