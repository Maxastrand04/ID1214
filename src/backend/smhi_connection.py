from src.external.retrieval import retrieve_data, Parameter_ids, closest_station_for_parameter
from src.errors.retrievalError import APIError
import json, datetime, math, time

def _dist_calc(station, lat_t, lon_t):
    lat = station.get("latitude")
    lon = station.get("longitude")
    km_per_deg_lat = 111.195
    mean_lat_rad = math.radians((lat + lat_t) * 0.5)
    km_per_deg_lon = km_per_deg_lat * math.cos(mean_lat_rad)

    d_lat_km = (lat_t - lat) * km_per_deg_lat
    d_lon_km = (lon_t - lon) * km_per_deg_lon
    return math.hypot(d_lat_km, d_lon_km)

def _get_parameter_at_position_big(latitude, longitude, param_name, period, time):
    c = 0
    stations = closest_station_for_parameter(latitude, longitude, param_name, big=True)
    print(f"Closest station: {stations[0]}")
    for station in stations:
        try:
            station_id = station.get("id")
            data = retrieve_data(param_name, period=period, station=station_id)
            ctime = datetime.datetime.now()
            print(f"Found {param_name} at {station_id} (try #{c}, {ctime - time}, distance: ~{round(_dist_calc(station, latitude, longitude), 4)}km)")
            break
        except APIError as e:
            #print(f"API ERROR: {e}")
            if "404" in str(e):
                c = c + 1
                continue
            print(f"API ERROR: {e}")
            raise
    return {
        "data": data,
        "c": c
    }


def get_weather_at_position(latitude, longitude, period="latest-day"):
    print(f"Getting weather for {latitude}:{longitude}...")
    full_data = {}
    t = datetime.datetime.now()
    for param_name, param_id in Parameter_ids.items():
        key = param_name.lower()
        c = 0
        stations = closest_station_for_parameter(latitude, longitude, param_name)
        #print(f"Closest station: {stations[0]}")
        for station in stations:
            time.sleep(0.5) #limit requests
            try:
                station_id = station.get("id")
                full_data[key] = retrieve_data(param_name, period=period, station=station_id)
                ctime = datetime.datetime.now()
                print(f"Found {param_name} at {station_id} (try #{c}, {ctime - t}, distance: ~{round(_dist_calc(station, latitude, longitude), 4)}km)")
                t = ctime
                break
            except APIError as e:
                #print(f"API ERROR: {e}")
                if "404" in str(e):
                    c = c + 1
                    continue
                print(f"API ERROR: {e}")
                raise
        if (not full_data.get(key)):
            print(f"WARNING: Parameter {param_name} could not find any station with recent data. Trying big list...")
            big_list_result = _get_parameter_at_position_big(latitude, longitude, param_name, period, t)
            full_data[key] = big_list_result.get("data")
            if (not full_data.get(key)):
                ctime = datetime.datetime.now()
                raise Exception(f"ERROR: missing data in field {param_name}! Tried all stations in big list. (c: {big_list_result.get('c')}, {ctime - t})")
    return(full_data)

def main():
    full_data = get_weather_at_position(59.8586, 17.6389)
    print(json.dumps(full_data, indent=2, default=str))


if __name__ == "__main__":
    main()
