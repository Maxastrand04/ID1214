from src.backend.sl_journey import find_trip, print_trip_short
from src.errors.journeyError import JourneyError
from src.ml.dataclass import ForecastRequest
from src.ml.forecast import Forecaster, ForecastRequest
from src.backend.smhi_connection import get_weather_at_position
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import json

timezone = ZoneInfo("Europe/Stockholm")
bucket = {} #global cache of forecasts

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

def _parse_time(time:str):
    a = datetime.fromisoformat(time).astimezone(timezone)
    return a

def _get_bucket_key(time:datetime, approx_pos:str):
    return (f"{time.year}/{time.month}/{time.day}|{time.hour}:{approx_pos}")

def _get_forecast(fc: Forecaster, weather_data, time:datetime, position:str):
    key = _get_bucket_key(time, position)
    if (key in bucket):
        print(f"Cache used, weather for {key}: {bucket[key]}")
        return bucket[key]
    fc_req = ForecastRequest(
        target_time = time,
        temperature = weather_data.get("temperature"),
        precipitation = weather_data.get("precipitation"),
        wind_speed = weather_data.get("wind_speed"),
        sunshine = weather_data.get("sunshine"),
        pressure = weather_data.get("pressure"),
        wind_direction = weather_data.get("wind_direction"),
        humidity = weather_data.get("humidity"),
        irradiance = weather_data.get("irradiance"),
    )
    a = fc.predict(fc_req)
    bucket[key] = a
    print(f"Cache NOT used, weather for {key}: {bucket[key]}")
    return a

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
        if (leg.get("transport") == "Walk"): #only get weather for walking
            coord_list.add(_round_coordinates(leg.get("origin_coords")))
            coord_list.add(_round_coordinates(leg.get("destination_coords")))

    wbc = {}
    for coord in coord_list:
        print(coord)
        lat, long = coord.split(":")
        wbc[coord] = get_weather_at_position(float(lat), float(long))

    fc = Forecaster()
    for leg in sl_trip:
        if (leg.get("transport") == "Walk"): #only get weather for walking, pt.2
            origin_coordinates = _round_coordinates(leg.get("origin_coords"))
            destination_coordinates = _round_coordinates(leg.get("destination_coords"))
            origin_weather = wbc[origin_coordinates]
            destination_weather = wbc[destination_coordinates]

            leg["origin_weather"] = _get_forecast(fc, origin_weather, _parse_time(leg.get("departure")), origin_coordinates)
            leg["destination_weather"] = _get_forecast(fc, destination_weather, _parse_time(leg.get("arrival")), destination_coordinates)
    return sl_trip


if (__name__ == "__main__"):
    trip = get_weather_along_trip(59.566807, 17.525569)
    print(trip)
