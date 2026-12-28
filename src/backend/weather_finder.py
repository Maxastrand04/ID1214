from src.backend.sl_journey import find_trip, print_trip_short
from src.errors.journeyError import JourneyError
from src.ml.dataclass import ForecastRequest
from src.ml.forecast import Forecaster, ForecastRequest
from src.backend.smhi_connection import get_weather_at_position
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import json

def _round_coordinates(coordinates, accuracy=4):
    """
    Gets position of a coordinate, and rounds it, for lowering API calls.
    Lower value => less API calls (theoretically), but less accuracy.

    Returns:
        "x:y".
    """
    lat = round(coordinates[0], accuracy)
    long = round(coordinates[1], accuracy)
    t = f"{lat}:{long}"
    return(t)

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
    coord_list = set()
    for leg in sl_trip:
        coord_list.add(_round_coordinates(leg.get("origin_coords")))
        coord_list.add(_round_coordinates(leg.get("destination_coords")))

    wbc = {}
    for coord in coord_list:
        print(coord)
        lat, long = coord.split(":")
        wbc[coord] = get_weather_at_position(float(lat), float(long))

    fc = Forecaster()
    now = datetime.now(ZoneInfo("Europe/Stockholm"))

    for leg in sl_trip:
        origin_key = _round_coordinates(leg.get("origin_coords"))
        destination_key = _round_coordinates(leg.get("destination_coords"))

        origin_weather = wbc[origin_key]
        destination_weather = wbc[destination_key]

        origin_time = datetime.fromisoformat(leg.get("departure")).astimezone(ZoneInfo("Europe/Stockholm"))
        fc_request_origin = ForecastRequest(
            target_time = origin_time,
            temperature = origin_weather.get("temperature"),
            precipitation = origin_weather.get("precipitation"),
            wind_speed = origin_weather.get("wind_speed"),
            sunshine = origin_weather.get("sunshine"),
            pressure = origin_weather.get("pressure"),
            wind_direction = origin_weather.get("wind_direction"),
            humidity = origin_weather.get("humidity"),
            irradiance = origin_weather.get("irradiance"),
        )
        destination_time = datetime.fromisoformat(leg.get("arrival")).astimezone(ZoneInfo("Europe/Stockholm"))
        fc_request_destination = ForecastRequest(
            target_time = destination_time,
            temperature = destination_weather.get("temperature"),
            precipitation = destination_weather.get("precipitation"),
            wind_speed = destination_weather.get("wind_speed"),
            sunshine = destination_weather.get("sunshine"),
            pressure = destination_weather.get("pressure"),
            wind_direction = destination_weather.get("wind_direction"),
            humidity = destination_weather.get("humidity"),
            irradiance = destination_weather.get("irradiance"),
        )
        print(f"Forecasting...")
        leg["origin_forecast"] = fc.predict(fc_request_origin)
        leg["destination_forecast"] = fc.predict(fc_request_destination)
    return sl_trip


if (__name__ == "__main__"):
    trip = get_weather_along_trip(59.566807, 17.525569)
    print(trip)
