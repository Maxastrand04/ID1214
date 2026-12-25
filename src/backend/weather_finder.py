from src.backend.sl_journey import find_trip, print_trip_short
from src.errors.journeyError import JourneyError
from src.ml.dataclass import ForecastRequest
from src.ml.forecast import Forecaster, ForecastRequest
from src.backend.smhi_connection import get_weather_at_position

def _round_coordiantes(coordinates, accuracy=4):
    """
    Gets position of a coordinate, and rounds it, for lowering API calls.
    Lower value => less API calls (theoretically), but less accuracy.

    Returns:
        [x, y].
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
    coord_list = {}
    for leg in sl_trip:
        origin_coords = _round_coordiantes(leg.get("origin_coords"))
        destination_coords = _round_coordiantes(leg.get("destination_coords"))
        #print(f"Origin coordinates: {origin_coords} | Destination coordinates: {destination_coords}")
        coord_list[origin_coords] = {}
        coord_list[destination_coords] = {}
    

    #TODO: Call SMHI API for data over last week(?) at each station
    for coord, value in coord_list.items():
        print(coord)
        lat, long = coord.split(":")
        weather = get_weather_at_position(float(lat), float(long), period="latest-months")

        fc_request = ForecastRequest(
            target_time="",
            temperature=weather.get("temperature"),
            precipitation=weather.get("precipitation"),
            wind_speed=weather.get("wind_speed"),
            sunshine=weather.get("sunshine"),
            pressure=weather.get("pressure"),
            wind_direction=weather.get("wind_direction"),
            humidity=weather.get("humidity"),
            irradiance=weather.get("irradiance"),
        )

        #TODO: Call AI program for weather prediction at those points, with the data
        fc = Forecaster()
        print(f"Forecasting...")
        coord_list[coord] = fc.predict(fc_request)

    #TODO: Return predicted data, not just the SL trip.
    for i, leg in enumerate(sl_trip):
        #TODO: Check what coordinate is correct for each stop, and get forecasted weather data.
        origin_coords = _round_coordiantes(leg.get("origin_coords"))
        destination_coords = _round_coordiantes(leg.get("destination_coords"))
        leg["origin_forecast"] = coord_list[origin_coords]
        leg["destination_forecast"] = coord_list[destination_coords]
    return sl_trip


if (__name__ == "__main__"):
    trip = get_weather_along_trip(59.566807, 17.525569)
    print(trip)
