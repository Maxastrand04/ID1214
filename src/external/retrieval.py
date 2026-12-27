"""Try the SMHI observation API and print what it returns.

Run with: python3 -m src.retrieval (from the repo root)
"""

import json, math
from datetime import datetime, timezone
from http.client import HTTPException
from urllib.error import URLError
from urllib.request import urlopen

from src.errors.retrievalError import InvalidParameterError, APIError

BASE_URL = "https://opendata-download-metobs.smhi.se/api/version/1.0"
BIG_STATION_LIST_PATH = "src/external/smhi_stations_big.json"
SMALL_STATION_LIST_PATH = "src/external/smhi_stations_small.json" #prefer this!

# Station_id

Stations: dict[str, int] = {
    "Observatoriekullen_A": 98230,
    "Bromma": 97200,
    "Tullinge": 97100,
    "Stockholm_sol": 98735,
    "Adelsö A": 97280,
}

Parameter_ids: dict[str, int] = {
    "Temperature": 1,
    "Precipitation": 7,
    "Wind_speed": 4,
    "Sunshine": 10,
    "Pressure": 9,
    "Wind_direction": 3,
    "Humidity": 6,
    "Irradiance": 11,
}
# parameter_id

# (name, parameter_id, station_id)
Parameters: dict[str, list] = {
    "temperature": [Parameter_ids["Temperature"], Stations["Observatoriekullen_A"]],
    "precipitation": [Parameter_ids["Precipitation"], Stations["Adelsö A"]],
    "wind_speed": [Parameter_ids["Wind_speed"], Stations["Bromma"]],
    "sunshine": [Parameter_ids["Sunshine"], Stations["Stockholm_sol"]],
    "pressure": [Parameter_ids["Pressure"], Stations["Bromma"]],
    "wind_direction": [Parameter_ids["Wind_direction"], Stations["Bromma"]],
    "humidity": [Parameter_ids["Humidity"], Stations["Observatoriekullen_A"]],
    "irradiance": [Parameter_ids["Irradiance"], Stations["Stockholm_sol"]],
}

def closest_station_for_parameter(latitude, longitude, parameter, big: bool=False):
    """
    Finds the closest station to a set of coordinates.

    param:
        latitude: The latitude coordinate
        longitude: The longitude coordinate
        parameter: The parameter name
        big: Wether to use the big list or not.

    returns:
        A sorted list of the stations by distance.
    """

    parameter_key = parameter.lower()
    if parameter in Parameter_ids:
        parameter_id = Parameter_ids[parameter]
    elif parameter_key in Parameters:
        parameter_id = Parameters[parameter_key][0]
    else:
        raise InvalidParameterError(
            f"Unknown parameter '{parameter}'. Available: {', '.join(Parameters)}"
        )
    if (big == True): #Big should only be called if no station is found for small!
        with open(BIG_STATION_LIST_PATH, "r") as station_list_file:
            stations = json.load(station_list_file)[f"{parameter_id}"]
    else:
        with open(SMALL_STATION_LIST_PATH, "r") as station_list_file:
            stations = json.load(station_list_file)[f"{parameter_id}"]

    longitude_scale = math.cos(math.radians(latitude))

    def _distance_sq(station):
        lat = station.get("latitude")
        long = station.get("longitude")
        d_lat = lat - latitude
        d_lon = (long - longitude) * longitude_scale
        return(math.pow(d_lat, 2) + math.pow(d_lon, 2))

    sorted_stations = sorted(stations, key=_distance_sq)
    return sorted_stations

def _fetch_observations(parameter_name, period="latest-day", station="default"):
    """Return the parsed JSON response for one parameter at one station."""

    parameter_id, station_id = Parameters[parameter_name]

    if (station != "default"):
        station_id = station

    url = (
        f"{BASE_URL}/parameter/{parameter_id}/station/{station_id}"
        f"/period/{period}/data.json"
    )
    with urlopen(url, timeout=30) as response:
        return json.load(response)


def _to_utc(milliseconds):
    """Convert an SMHI timestamp to a UTC datetime."""
    return datetime.fromtimestamp(milliseconds / 1000, tz=timezone.utc)


def retrieve_data(parameter_name, period="latest-day", station="default"):
    """
    Fetching the data from the SMHI API. This needs to know what parameter to get, what station to get it from
    and what time period the data should come from. It will then return the response in JSON format.

    args:
        parameter_name: the name of the API parameter you want to fetch, look at Parameters to find what parameters are available
        period: the date of the data you want to retrieve
        station: the ID of a station to try for. Will default to closest KTH station if not selected.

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
    parameter_name = parameter_name.lower()
    if parameter_name not in Parameters:
        raise InvalidParameterError(
            f"Unknown parameter '{parameter_name}'. Available: {', '.join(Parameters)}"
        )

    try:
        observations = _fetch_observations(parameter_name, period, station)["value"] or []
        for value in observations:
            value["date"] = _to_utc(value["date"])
        return observations
    except (URLError, TimeoutError, ValueError, KeyError) as error:
        raise APIError(
            f"Could not retrieve {parameter_name} for period {period}: {error}"
        ) from error


def _fetch_archive_csv(parameter_name):
    """Return the corrected-archive CSV text for one parameter at one station."""

    parameter_id, station_id = Parameters[parameter_name]

    url = (
        f"{BASE_URL}/parameter/{parameter_id}/station/{station_id}"
        f"/period/corrected-archive/data.csv"
    )
    with urlopen(url, timeout=30) as response:
        return response.read().decode("utf-8-sig")


def _parse_archive_csv(text):
    """Turn archive CSV text into the same row dicts that retrieve_data returns."""
    lines = text.splitlines()

    for index, line in enumerate(lines):
        if line.startswith("Datum;"):
            data_lines = lines[index + 1 :]
            break
    else:
        raise ValueError("no 'Datum;' header line found")

    rows = []
    for line in data_lines:
        if not line.strip():
            continue
        # Columns after the first four only hold notes about the file.
        date, time, value, quality = line.split(";")[:4]
        observed_at = datetime.fromisoformat(f"{date}T{time}+00:00")
        rows.append(
            {
                "date": round(observed_at.timestamp() * 1000),
                "value": value,
                "quality": quality,
            }
        )
    return rows


def retrieve_archive(parameter_name):
    """
    Fetching the quality-controlled history from the SMHI API. This period only exists as CSV,
    so the rows get converted to the same shape that retrieve_data returns.

    args:
        parameter_name: the name of the API parameter you want to fetch, look at Parameters to find what parameters are available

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
        APIError: When the download fails or the file is not in the expected format
    """
    if parameter_name not in Parameters:
        raise InvalidParameterError(
            f"Unknown parameter '{parameter_name}'. Available: {', '.join(Parameters)}"
        )

    try:
        #return _parse_archive_csv(_fetch_archive_csv(parameter_name))
        observations = _parse_archive_csv(_fetch_archive_csv(parameter_name))
        for value in observations:
            value["date"] = _to_utc(value["date"])
        return observations
    except (URLError, TimeoutError, HTTPException, ValueError) as error:
        raise APIError(
            f"Could not retrieve archive for {parameter_name}: {error}"
        ) from error


def main():
    """Quick check that both public functions return rows for one parameter."""
    for fetch in (retrieve_data, retrieve_archive):
        rows = fetch("temperature")
        print(f"{fetch.__name__}: {len(rows)} rows")
        if rows:
            print(f"  first: {rows[0]}")


if __name__ == "__main__":
    main()
