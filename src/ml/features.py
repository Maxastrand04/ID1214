"""Feature engineering for ML weather forecasting.

Exposes one public function: build_features.
Everything else in this module is internal.
"""


import math
from datetime import datetime, timedelta
from typing import Any

import numpy as np

from src.errors.forecastError import (
    ForecastHorizonError,
    InsufficientObservationsError,
    InvalidTargetTimeError,
)
from src.ml.dataclass import ForecastRequest

__all__ = ["build_features"]

_MAX_HORIZON_HOURS = 24

_RAW_PARAMETERS: tuple[str, ...] = (
    "temperature",
    "humidity",
    "wind_speed",
    "weather_code",
    "cloud_cover",
    "sunshine",
)
_PARAM_IDX: dict[str, int] = {name: i for i, name in enumerate(_RAW_PARAMETERS)}


def build_features(request: ForecastRequest, lookback_days: int = 7) -> np.ndarray:
    """Validate a forecast request and build its (1, 46) feature vector."""
    target_hour = _floor_to_hour(request.target_time)

    latest_obs, grid_start, values, is_rain, is_snow = _build_hourly_grid(
        request, lookback_days
    )

    lead_hours = int((target_hour - latest_obs).total_seconds() // 3600)
    if lead_hours <= 0:
        raise InvalidTargetTimeError(
            f"Target time {target_hour.isoformat()} must be after latest observation "
            f"{latest_obs.isoformat()}."
        )
    if lead_hours > _MAX_HORIZON_HOURS:
        raise ForecastHorizonError(
            f"Target time {target_hour.isoformat()} is {lead_hours} hours past latest "
            f"observation {latest_obs.isoformat()}, exceeding the {_MAX_HORIZON_HOURS}h horizon."
        )

    return _build_feature_vector(
        target_hour=target_hour,
        grid_start=grid_start,
        values=values,
        is_rain=is_rain,
        is_snow=is_snow,
        lookback_days=lookback_days,
    )


def _floor_to_hour(dt: datetime) -> datetime:
    return dt.replace(minute=0, second=0, microsecond=0)


def _is_snow_code(code: float) -> bool:
    if math.isnan(code):
        return False
    return (
        (170 <= code < 180)
        or (185 <= code <= 189)
        or (70 <= code < 80)
        or (85 <= code <= 89)
    )


def _is_rain_code(code: float) -> bool:
    if math.isnan(code):
        return False
    return (
        (150 <= code < 170)
        or (180 <= code < 185)
        or (20 <= code < 30)
        or (50 <= code < 70)
        or (80 <= code < 85)
    )


def _nanmean(arr: np.ndarray) -> float:
    valid = arr[~np.isnan(arr)]
    return float(valid.mean()) if valid.size else math.nan


def _nanmin(arr: np.ndarray) -> float:
    valid = arr[~np.isnan(arr)]
    return float(valid.min()) if valid.size else math.nan


def _nanmax(arr: np.ndarray) -> float:
    valid = arr[~np.isnan(arr)]
    return float(valid.max()) if valid.size else math.nan


def _parse_float(raw: Any) -> float:
    if raw is None or raw == "":
        return math.nan
    try:
        return float(raw)
    except (TypeError, ValueError):
        return math.nan


def _build_hourly_grid(
    request: ForecastRequest,
    lookback_days: int,
) -> tuple[datetime, datetime, np.ndarray, np.ndarray, np.ndarray]:
    parsed: list[tuple[int, datetime, float]] = []
    for param in _RAW_PARAMETERS:
        p_idx = _PARAM_IDX[param]
        rows = getattr(request, param)
        for row in rows:
            obs_dt = _floor_to_hour(row["date"])
            val = _parse_float(row.get("value"))
            if not math.isnan(val):
                parsed.append((p_idx, obs_dt, val))

    if not parsed:
        raise InsufficientObservationsError("No valid observations were provided.")

    earliest_obs = min(dt for _, dt, _ in parsed)
    latest_obs = max(dt for _, dt, _ in parsed)

    grid_hours = max(lookback_days, 7) * 24
    grid_start = latest_obs - timedelta(hours=grid_hours - 1)
    if earliest_obs > grid_start:
        raise InsufficientObservationsError(
            f"Observations start at {earliest_obs.isoformat()}, which does not cover the "
            f"required {grid_hours}h window ending at {latest_obs.isoformat()}."
        )

    values = np.full((grid_hours, len(_RAW_PARAMETERS)), np.nan, dtype=np.float64)
    for p_idx, obs_dt, val in parsed:
        h_idx = int((obs_dt - grid_start).total_seconds() // 3600)
        if 0 <= h_idx < grid_hours:
            values[h_idx, p_idx] = val

    wcode = values[:, _PARAM_IDX["weather_code"]]
    is_rain = np.full(grid_hours, np.nan, dtype=np.float64)
    is_snow = np.full(grid_hours, np.nan, dtype=np.float64)
    for i in range(grid_hours):
        code = wcode[i]
        if not math.isnan(code):
            is_rain[i] = 1.0 if _is_rain_code(code) else 0.0
            is_snow[i] = 1.0 if _is_snow_code(code) else 0.0

    return latest_obs, grid_start, values, is_rain, is_snow


def _at_time(
    arr: np.ndarray,
    grid_start: datetime,
    dt: datetime,
    col: int | None = None,
) -> float:
    idx = int((dt - grid_start).total_seconds() // 3600)
    if idx < 0 or idx >= arr.shape[0]:
        return math.nan
    return float(arr[idx] if col is None else arr[idx, col])


def _build_feature_vector(
    target_hour: datetime,
    grid_start: datetime,
    values: np.ndarray,
    is_rain: np.ndarray,
    is_snow: np.ndarray,
    lookback_days: int,
) -> np.ndarray:
    last_idx = values.shape[0] - 1

    last_temp = float(values[last_idx, _PARAM_IDX["temperature"]])
    last_hum = float(values[last_idx, _PARAM_IDX["humidity"]])
    last_wind = float(values[last_idx, _PARAM_IDX["wind_speed"]])
    last_cloud = float(values[last_idx, _PARAM_IDX["cloud_cover"]])
    last_sun = float(values[last_idx, _PARAM_IDX["sunshine"]])
    last_rain = float(is_rain[last_idx])
    last_snow = float(is_snow[last_idx])

    t_6h_ago = float(values[last_idx - 6, _PARAM_IDX["temperature"]])
    t_24h_ago = float(values[last_idx - 24, _PARAM_IDX["temperature"]])
    trend_6h = (
        last_temp - t_6h_ago
        if not (math.isnan(last_temp) or math.isnan(t_6h_ago))
        else math.nan
    )
    trend_24h = (
        last_temp - t_24h_ago
        if not (math.isnan(last_temp) or math.isnan(t_24h_ago))
        else math.nan
    )

    w3 = values[-72:]
    r3 = is_rain[-72:]
    s3 = is_snow[-72:]

    lb_hours = lookback_days * 24
    wlb = values[-lb_hours:]
    rlb = is_rain[-lb_hours:]
    slb = is_snow[-lb_hours:]

    doy = target_hour.timetuple().tm_yday
    doy_sin = math.sin(2.0 * math.pi * doy / 365.25)
    doy_cos = math.cos(2.0 * math.pi * doy / 365.25)

    h = target_hour.hour
    hour_sin = math.sin(2.0 * math.pi * h / 24.0)
    hour_cos = math.cos(2.0 * math.pi * h / 24.0)

    t1 = target_hour - timedelta(hours=24)
    t2 = target_hour - timedelta(hours=48)
    t7 = target_hour - timedelta(hours=168)

    row = (
        float(h),
        hour_sin,
        hour_cos,
        doy_sin,
        doy_cos,
        _at_time(values, grid_start, t1, _PARAM_IDX["temperature"]),
        _at_time(values, grid_start, t1, _PARAM_IDX["humidity"]),
        _at_time(values, grid_start, t1, _PARAM_IDX["wind_speed"]),
        _at_time(values, grid_start, t1, _PARAM_IDX["cloud_cover"]),
        _at_time(values, grid_start, t1, _PARAM_IDX["sunshine"]),
        _at_time(is_rain, grid_start, t1),
        _at_time(is_snow, grid_start, t1),
        _at_time(values, grid_start, t2, _PARAM_IDX["temperature"]),
        _at_time(values, grid_start, t2, _PARAM_IDX["wind_speed"]),
        _at_time(values, grid_start, t2, _PARAM_IDX["sunshine"]),
        _at_time(values, grid_start, t7, _PARAM_IDX["temperature"]),
        _at_time(values, grid_start, t7, _PARAM_IDX["wind_speed"]),
        last_temp,
        last_hum,
        last_wind,
        last_cloud,
        last_sun,
        last_rain,
        last_snow,
        trend_6h,
        trend_24h,
        _nanmean(w3[:, _PARAM_IDX["temperature"]]),
        _nanmin(w3[:, _PARAM_IDX["temperature"]]),
        _nanmax(w3[:, _PARAM_IDX["temperature"]]),
        _nanmean(w3[:, _PARAM_IDX["wind_speed"]]),
        _nanmax(w3[:, _PARAM_IDX["wind_speed"]]),
        _nanmean(w3[:, _PARAM_IDX["humidity"]]),
        _nanmean(w3[:, _PARAM_IDX["cloud_cover"]]),
        _nanmean(w3[:, _PARAM_IDX["sunshine"]]),
        _nanmean(r3),
        _nanmean(s3),
        _nanmean(wlb[:, _PARAM_IDX["temperature"]]),
        _nanmin(wlb[:, _PARAM_IDX["temperature"]]),
        _nanmax(wlb[:, _PARAM_IDX["temperature"]]),
        _nanmean(wlb[:, _PARAM_IDX["wind_speed"]]),
        _nanmax(wlb[:, _PARAM_IDX["wind_speed"]]),
        _nanmean(wlb[:, _PARAM_IDX["humidity"]]),
        _nanmean(wlb[:, _PARAM_IDX["cloud_cover"]]),
        _nanmean(wlb[:, _PARAM_IDX["sunshine"]]),
        _nanmean(rlb),
        _nanmean(slb),
    )
    return np.array([row], dtype=np.float64)
