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
    "precipitation",
    "wind_speed",
    "sunshine",
    "pressure",
    "wind_direction",
    "humidity",
    "irradiance",
)
_SCALAR_PARAMETERS: tuple[str, ...] = (
    "temperature",
    "precipitation",
    "wind_speed",
    "sunshine",
    "pressure",
    "humidity",
    "irradiance",
)
_PARAM_IDX: dict[str, int] = {name: i for i, name in enumerate(_RAW_PARAMETERS)}


def build_features(request: ForecastRequest, lookback_days: int = 7) -> np.ndarray:
    """Validate a forecast request and build its (1, n_features) feature vector."""
    target_hour = _floor_to_hour(request.target_time)

    latest_obs, grid_start, values = _build_hourly_grid(request, lookback_days)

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
        lead_hours=lead_hours,
        grid_start=grid_start,
        values=values,
        lookback_days=lookback_days,
    )


def _floor_to_hour(dt: datetime) -> datetime:
    return dt.replace(minute=0, second=0, microsecond=0)


def _nanmean(arr: np.ndarray) -> float:
    valid = arr[~np.isnan(arr)]
    return float(valid.mean()) if valid.size else math.nan


def _nansum(arr: np.ndarray) -> float:
    valid = arr[~np.isnan(arr)]
    return float(valid.sum()) if valid.size else math.nan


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


def _diff(current: float, previous: float) -> float:
    if math.isnan(current) or math.isnan(previous):
        return math.nan
    return current - previous


def _dew_point_array(temp: np.ndarray, rh: np.ndarray) -> np.ndarray:
    """Compute dew point (C) from air temperature (C) and relative humidity (%)."""
    out = np.full(temp.shape, np.nan, dtype=np.float64)
    valid = ~np.isnan(temp) & ~np.isnan(rh)
    if not np.any(valid):
        return out
    t_v = temp[valid]
    rh_v = np.clip(rh[valid], 1.0, 100.0)
    a, b = 17.625, 243.04
    gamma = np.log(rh_v / 100.0) + (a * t_v) / (b + t_v)
    out[valid] = (b * gamma) / (a - gamma)
    return out


def _build_hourly_grid(
    request: ForecastRequest,
    lookback_days: int,
) -> tuple[datetime, datetime, np.ndarray]:
    parsed: list[tuple[int, datetime, float]] = []
    for param in _RAW_PARAMETERS:
        p_idx = _PARAM_IDX[param]
        rows = getattr(request, param) or []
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

    return latest_obs, grid_start, values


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
    lead_hours: int,
    grid_start: datetime,
    values: np.ndarray,
    lookback_days: int,
) -> np.ndarray:
    last_idx = values.shape[0] - 1
    lb_hours = lookback_days * 24

    doy = target_hour.timetuple().tm_yday
    doy_sin = math.sin(2.0 * math.pi * doy / 365.25)
    doy_cos = math.cos(2.0 * math.pi * doy / 365.25)

    h = target_hour.hour
    hour_sin = math.sin(2.0 * math.pi * h / 24.0)
    hour_cos = math.cos(2.0 * math.pi * h / 24.0)

    row: list[float] = [
        float(lead_hours),
        float(h),
        hour_sin,
        hour_cos,
        doy_sin,
        doy_cos,
    ]

    # Scalar parameters: lags, trends, rolling windows, and same-hour-prior-days lookups.
    t1 = target_hour - timedelta(hours=24)
    t2 = target_hour - timedelta(hours=48)

    for param in _SCALAR_PARAMETERS:
        col = _PARAM_IDX[param]
        series = values[:, col]
        cur = float(series[last_idx])
        lag1 = float(series[last_idx - 1])
        lag3 = float(series[last_idx - 3])
        lag6 = float(series[last_idx - 6])
        lag24 = float(series[last_idx - 24])

        row.extend(
            [
                cur,
                lag1,
                lag3,
                lag6,
                lag24,
                _diff(cur, lag3),
                _diff(cur, lag6),
                _diff(cur, lag24),
                _at_time(values, grid_start, t1, col),
                _at_time(values, grid_start, t2, col),
            ]
        )

        if param == "precipitation":
            row.extend(
                [
                    _nansum(series[-6:]),
                    _nansum(series[-24:]),
                    _nansum(series[-72:]),
                    _nansum(series[-lb_hours:]),
                ]
            )
        else:
            row.extend(
                [
                    _nanmean(series[-6:]),
                    _nanmean(series[-24:]),
                    _nanmean(series[-72:]),
                    _nanmean(series[-lb_hours:]),
                ]
            )

    # Extra temperature and wind range features over 3 days and full lookback.
    t_col = _PARAM_IDX["temperature"]
    w_col = _PARAM_IDX["wind_speed"]
    row.extend(
        [
            _nanmin(values[-72:, t_col]),
            _nanmax(values[-72:, t_col]),
            _nanmin(values[-lb_hours:, t_col]),
            _nanmax(values[-lb_hours:, t_col]),
            _nanmax(values[-72:, w_col]),
            _nanmax(values[-lb_hours:, w_col]),
        ]
    )

    # Cyclical wind direction features (sine and cosine components).
    wdir_rad = np.deg2rad(values[:, _PARAM_IDX["wind_direction"]])
    wdir_sin = np.sin(wdir_rad)
    wdir_cos = np.cos(wdir_rad)
    for comp in (wdir_sin, wdir_cos):
        row.extend(
            [
                float(comp[last_idx]),
                float(comp[last_idx - 3]),
                float(comp[last_idx - 6]),
                float(comp[last_idx - 24]),
                _nanmean(comp[-6:]),
                _nanmean(comp[-24:]),
            ]
        )

    # Derived dew point and temperature-minus-dew-point spread (from temperature + humidity).
    dew_point = _dew_point_array(values[:, t_col], values[:, _PARAM_IDX["humidity"]])
    spread = values[:, t_col] - dew_point
    dp_cur = float(dew_point[last_idx])
    sp_cur = float(spread[last_idx])
    row.extend(
        [
            dp_cur,
            _diff(dp_cur, float(dew_point[last_idx - 6])),
            _diff(dp_cur, float(dew_point[last_idx - 24])),
            sp_cur,
            _diff(sp_cur, float(spread[last_idx - 6])),
            _nanmean(spread[-6:]),
        ]
    )

    return np.array([row], dtype=np.float64)
