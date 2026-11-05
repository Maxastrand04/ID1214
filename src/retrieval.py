"""Try the SMHI observation API and print what it returns.

Run with: python3 src/retrieval.py
"""

import json
from datetime import datetime, timezone
from urllib.error import URLError
from urllib.request import urlopen

from errors.retrievalError import InvalidParameterError, APIError

BASE_URL = "https://opendata-download-metobs.smhi.se/api/version/1.0"

# Station_id
Observatoriekullen_A = 98230
Bromma = 97200
Berga = 98040
Stockholm_sol = 98735

# parameter_id
Temperature = 1
Humidity = 6
Wind_speed = 4
Weather_code = 13
Cloud_cover = 16
Sunshine = 10

# (name, parameter_id, station_id)
Parameters: dict[str, list] = {
    "temperature":[ Temperature, Observatoriekullen_A ],
    "humidity":[ Humidity, Observatoriekullen_A ],
    "wind_speed":[ Wind_speed, Bromma ],
    "weather_code":[ Weather_code, Bromma ],
    "cloud_cover":[ Cloud_cover, Berga ],
    "sunshine":[ Sunshine, Stockholm_sol ],
}


def _fetch_observations(parameter_name, period="latest-day"):
    """Return the parsed JSON response for one parameter at one station."""

    parameter_id, station_id = Parameters[parameter_name]

    url = (
        f"{BASE_URL}/parameter/{parameter_id}/station/{station_id}"
        f"/period/{period}/data.json"
    )
    with urlopen(url, timeout=30) as response:
        return json.load(response)


def _to_utc(milliseconds):
    """Convert an SMHI timestamp to a UTC datetime."""
    return datetime.fromtimestamp(milliseconds / 1000, tz=timezone.utc)


def retrieve_data(parameter_name, period="latest-day"):
    """
    Fetching the data from the SMHI API. This needs to know what parameter to get, what station to get it from
    and what time period the data should come from. It will then return the response in JSON format.

    args:
        parameter_name: the name of the API parameter you want to fetch, look at Parameters to find what parameters are available
        period: the date of the data you want to retrieve

    returns:
        value: [
            {
              "date": ,
              "value": ,
              "quality":
            }
            ,
            ...
        ]

    raises:
        InvalidParameterError: When parameter_name is not in allowed list
        APIError: When retrieval of data fails because of any API error, request was good
    """
    if parameter_name not in Parameters:
        raise InvalidParameterError(
            f"Unknown parameter '{parameter_name}'. Available: {', '.join(Parameters)}"
        )

    try:
        return _fetch_observations(parameter_name, period)["value"] or []
    except (URLError, TimeoutError, ValueError, KeyError) as error:
        raise APIError(
            f"Could not retrieve {parameter_name} for period {period}: {error}"
        ) from error
