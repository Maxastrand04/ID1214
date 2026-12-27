"""Feature engineering for ML weather forecasting.

Exposes:
    - build_features: single-request feature vector for Forecaster.predict()
    - build_training_dataset: full model-ready dataset built from data/dataset.db
    - TrainingDataset: container returned by build_training_dataset
    - RAIN_THRESHOLD_MM: precipitation threshold (mm/h) defining rain_probability
"""

from collections.abc import Callable
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import math
from pathlib import Path
import sqlite3
from typing import Any

import numpy as np

from src.errors.forecastError import (
    ForecastHorizonError,
    InsufficientObservationsError,
    InvalidTargetTimeError,
)
from src.ml.dataclass import ForecastRequest

__all__ = [
    "RAIN_THRESHOLD_MM",
    "TrainingDataset",
    "build_features",
    "build_training_dataset",
    "feature_names",
]

_MAX_HORIZON_HOURS = 24
RAIN_THRESHOLD_MM = 0.2

_REPO_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_DATASET_PATH = _REPO_ROOT / "data" / "dataset.db"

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

FeatureBuilder = Callable[
    [np.ndarray, datetime, np.ndarray, np.ndarray, int],
    np.ndarray,
]


@dataclass
class TrainingDataset:
    """Model-ready feature matrix, targets, metadata, and persistence baselines."""

    X: np.ndarray
    targets: dict[str, np.ndarray]
    persistence: dict[str, np.ndarray]
    origin_times: np.ndarray
    target_times: np.ndarray
    lead_hours: np.ndarray
    lookback_days: int
    feature_names: tuple[str, ...]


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

    return _build_feature_matrix(
        values=values,
        grid_start=grid_start,
        origin_indices=np.array([values.shape[0] - 1], dtype=np.int64),
        lead_hours=np.array([lead_hours], dtype=np.int64),
        lookback_days=lookback_days,
    )


def build_training_dataset(
    dataset_path: Path = _DEFAULT_DATASET_PATH,
    lookback_days: int = 7,
    since: str | None = "2015-01-01",
    origin_stride: int = 13,
    horizons: tuple[int, ...] = tuple(range(1, _MAX_HORIZON_HOURS + 1)),
    location: str | None = None,
    feature_builder: FeatureBuilder | None = None,
) -> TrainingDataset:
    """Load wide observations from dataset.db and return a TrainingDataset.

    Uses the same feature builder as build_features() by default so training
    and inference stay identical. Pass a custom `feature_builder` to test
    alternative feature sets without changing the training script.
    """
    if lookback_days < 1:
        raise ValueError(f"lookback_days must be >= 1, got {lookback_days}.")
    if origin_stride < 1:
        raise ValueError(f"origin_stride must be >= 1, got {origin_stride}.")
    if not horizons or any(h < 1 or h > _MAX_HORIZON_HOURS for h in horizons):
        raise ValueError(
            f"horizons must be non-empty ints in 1..{_MAX_HORIZON_HOURS}, got {horizons}."
        )

    grid_start, values = _load_dataset_grid(
        dataset_path=Path(dataset_path),
        since=since,
        location=location,
    )

    min_origin_idx = max(lookback_days, 7) * 24 - 1
    max_origin_idx = values.shape[0] - 1 - max(horizons)
    if max_origin_idx < min_origin_idx:
        raise ValueError(
            f"Dataset at {dataset_path} has only {values.shape[0]} hours, "
            f"not enough for lookback_days={lookback_days} and max horizon {max(horizons)}h."
        )

    unique_origins = np.arange(min_origin_idx, max_origin_idx + 1, origin_stride, dtype=np.int64)
    horizons_arr = np.array(horizons, dtype=np.int64)
    origin_indices = np.repeat(unique_origins, len(horizons_arr))
    lead_hours_arr = np.tile(horizons_arr, len(unique_origins))
    target_indices = origin_indices + lead_hours_arr

    builder = feature_builder or _build_feature_matrix
    X = np.asarray(
        builder(values, grid_start, origin_indices, lead_hours_arr, lookback_days),
        dtype=np.float64,
    )
    if X.ndim != 2 or X.shape[0] != origin_indices.shape[0]:
        raise ValueError(
            f"feature_builder returned shape {X.shape}, expected ({origin_indices.shape[0]}, n_features)."
        )

    feature_names_out = (
        feature_names(lookback_days)
        if feature_builder is None
        else tuple(f"f{i}" for i in range(X.shape[1]))
    )

    targets = _extract_targets(values, target_indices)
    persistence = _extract_targets(values, origin_indices)

    grid_start_np = np.datetime64(grid_start.replace(tzinfo=None), "h")
    origin_times = grid_start_np + origin_indices.astype("timedelta64[h]")
    target_times = grid_start_np + target_indices.astype("timedelta64[h]")

    return TrainingDataset(
        X=X,
        targets=targets,
        persistence=persistence,
        origin_times=origin_times,
        target_times=target_times,
        lead_hours=lead_hours_arr.astype(np.int32),
        lookback_days=lookback_days,
        feature_names=feature_names_out,
    )


def _floor_to_hour(dt: datetime) -> datetime:
    return dt.replace(minute=0, second=0, microsecond=0)


def _parse_utc(ts: str) -> datetime:
    dt = datetime.fromisoformat(ts)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _parse_float(raw: Any) -> float:
    if raw is None or raw == "":
        return math.nan
    try:
        return float(raw)
    except (TypeError, ValueError):
        return math.nan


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


def _load_dataset_grid(
    dataset_path: Path,
    since: str | None,
    location: str | None,
) -> tuple[datetime, np.ndarray]:
    if not dataset_path.is_file():
        raise FileNotFoundError(
            f"Dataset database not found at {dataset_path}. "
            "Run `python3 -m src.ml.build_dataset` first."
        )

    cols = ", ".join(_RAW_PARAMETERS)
    clauses: list[str] = []
    params: list[Any] = []
    if since is not None:
        clauses.append("observed_at >= ?")
        params.append(since)
    if location is not None:
        clauses.append("location = ?")
        params.append(location)

    where_sql = f"WHERE {' AND '.join(clauses)} " if clauses else ""
    query = f"SELECT observed_at, {cols} FROM observation {where_sql}ORDER BY observed_at ASC"

    timestamps: list[datetime] = []
    raw_rows: list[tuple[Any, ...]] = []
    with closing(sqlite3.connect(f"file:{dataset_path}?mode=ro", uri=True)) as conn:
        for row in conn.execute(query, params):
            timestamps.append(_floor_to_hour(_parse_utc(row[0])))
            raw_rows.append(row[1:])

    if not timestamps:
        raise ValueError(f"No rows found in {dataset_path} matching since={since!r}, location={location!r}.")

    grid_start = timestamps[0]
    grid_end = timestamps[-1]
    n_hours = int((grid_end - grid_start).total_seconds() // 3600) + 1

    values = np.full((n_hours, len(_RAW_PARAMETERS)), np.nan, dtype=np.float64)
    for dt, row_vals in zip(timestamps, raw_rows):
        h_idx = int((dt - grid_start).total_seconds() // 3600)
        if 0 <= h_idx < n_hours:
            for p_idx, val in enumerate(row_vals):
                if val is not None:
                    values[h_idx, p_idx] = float(val)

    return grid_start, values


def _extract_targets(values: np.ndarray, indices: np.ndarray) -> dict[str, np.ndarray]:
    precip = values[indices, _PARAM_IDX["precipitation"]].astype(np.float64, copy=True)
    rain_prob = np.where(np.isnan(precip), np.nan, (precip >= RAIN_THRESHOLD_MM).astype(np.float64))
    return {
        "temperature": values[indices, _PARAM_IDX["temperature"]].astype(np.float64, copy=True),
        "precipitation": precip,
        "rain_probability": rain_prob,
        "wind_speed": values[indices, _PARAM_IDX["wind_speed"]].astype(np.float64, copy=True),
        "sunshine": values[indices, _PARAM_IDX["sunshine"]].astype(np.float64, copy=True),
    }


def _rolling_nansum(series: np.ndarray, indices: np.ndarray, window: int) -> np.ndarray:
    valid = ~np.isnan(series)
    vals = np.where(valid, series, 0.0)
    csum = np.empty(series.shape[0] + 1, dtype=np.float64)
    csum[0] = 0.0
    np.cumsum(vals, out=csum[1:])
    ccnt = np.empty(series.shape[0] + 1, dtype=np.int64)
    ccnt[0] = 0
    np.cumsum(valid, out=ccnt[1:])
    end = indices + 1
    start = end - window
    win_sum = csum[end] - csum[start]
    win_cnt = ccnt[end] - ccnt[start]
    return np.where(win_cnt > 0, win_sum, np.nan)


def _rolling_nanmean(series: np.ndarray, indices: np.ndarray, window: int) -> np.ndarray:
    valid = ~np.isnan(series)
    vals = np.where(valid, series, 0.0)
    csum = np.empty(series.shape[0] + 1, dtype=np.float64)
    csum[0] = 0.0
    np.cumsum(vals, out=csum[1:])
    ccnt = np.empty(series.shape[0] + 1, dtype=np.int64)
    ccnt[0] = 0
    np.cumsum(valid, out=ccnt[1:])
    end = indices + 1
    start = end - window
    win_sum = csum[end] - csum[start]
    win_cnt = ccnt[end] - ccnt[start]
    safe_cnt = np.where(win_cnt > 0, win_cnt, 1)
    return np.where(win_cnt > 0, win_sum / safe_cnt, np.nan)


def _rolling_nanextrema(
    series: np.ndarray,
    indices: np.ndarray,
    window: int,
    mode: str,
) -> np.ndarray:
    offsets = np.arange(window - 1, -1, -1, dtype=np.int64)
    win = series[indices[:, None] - offsets[None, :]]
    valid = ~np.isnan(win)
    has_valid = np.any(valid, axis=1)
    if mode == "min":
        filled = np.where(valid, win, np.inf)
        agg = np.min(filled, axis=1)
    else:
        filled = np.where(valid, win, -np.inf)
        agg = np.max(filled, axis=1)
    return np.where(has_valid, agg, np.nan)


def _calendar_at_indices(
    grid_start: datetime,
    target_indices: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    min_idx = int(np.min(target_indices))
    max_idx = int(np.max(target_indices))
    span = max_idx - min_idx + 1

    start_dt = grid_start + timedelta(hours=min_idx)
    base_midnight = start_dt.replace(hour=0, minute=0, second=0, microsecond=0)
    offset = start_dt.hour
    total_hours = offset + span
    n_days = (total_hours + 23) // 24

    day_doys = np.array(
        [(base_midnight + timedelta(days=d)).timetuple().tm_yday for d in range(n_days)],
        dtype=np.float64,
    )
    doy_span = np.repeat(day_doys, 24)[offset : offset + span]
    hour_span = (np.arange(offset, offset + span, dtype=np.int64) % 24).astype(np.float64)

    rel = target_indices - min_idx
    return hour_span[rel], doy_span[rel]


def feature_names(lookback_days: int = 7) -> tuple[str, ...]:
    """Return the ordered feature names produced by build_features()."""
    lb = f"{lookback_days}d"
    names: list[str] = [
        "lead_hours",
        "target_hour",
        "hour_sin",
        "hour_cos",
        "doy_sin",
        "doy_cos",
    ]
    for param in _SCALAR_PARAMETERS:
        agg = "sum" if param == "precipitation" else "mean"
        names.extend(
            [
                f"{param}_cur",
                f"{param}_lag1h",
                f"{param}_lag3h",
                f"{param}_lag6h",
                f"{param}_lag24h",
                f"{param}_diff3h",
                f"{param}_diff6h",
                f"{param}_diff24h",
                f"{param}_same_hour_1d",
                f"{param}_same_hour_2d",
                f"{param}_{agg}_6h",
                f"{param}_{agg}_24h",
                f"{param}_{agg}_72h",
                f"{param}_{agg}_{lb}",
            ]
        )
    names.extend(
        [
            "temperature_min_72h",
            "temperature_max_72h",
            f"temperature_min_{lb}",
            f"temperature_max_{lb}",
            "wind_speed_max_72h",
            f"wind_speed_max_{lb}",
        ]
    )
    for comp in ("sin", "cos"):
        names.extend(
            [
                f"wind_dir_{comp}_cur",
                f"wind_dir_{comp}_lag3h",
                f"wind_dir_{comp}_lag6h",
                f"wind_dir_{comp}_lag24h",
                f"wind_dir_{comp}_mean_6h",
                f"wind_dir_{comp}_mean_24h",
            ]
        )
    names.extend(
        [
            "dew_point_cur",
            "dew_point_diff6h",
            "dew_point_diff24h",
            "dew_spread_cur",
            "dew_spread_diff6h",
            "dew_spread_mean_6h",
        ]
    )
    return tuple(names)


def _build_feature_matrix(
    values: np.ndarray,
    grid_start: datetime,
    origin_indices: np.ndarray,
    lead_hours: np.ndarray,
    lookback_days: int,
) -> np.ndarray:
    """Compute the (n_samples, n_features) matrix from a contiguous hourly grid."""
    lb_hours = lookback_days * 24
    target_indices = origin_indices + lead_hours
    t1_indices = target_indices - 24
    t2_indices = target_indices - 48

    unique_origins, inv = np.unique(origin_indices, return_inverse=True)

    hours, doys = _calendar_at_indices(grid_start, target_indices)
    hour_sin = np.sin(2.0 * np.pi * hours / 24.0)
    hour_cos = np.cos(2.0 * np.pi * hours / 24.0)
    doy_sin = np.sin(2.0 * np.pi * doys / 365.25)
    doy_cos = np.cos(2.0 * np.pi * doys / 365.25)

    cols: list[np.ndarray] = [
        lead_hours.astype(np.float64),
        hours,
        hour_sin,
        hour_cos,
        doy_sin,
        doy_cos,
    ]

    for param in _SCALAR_PARAMETERS:
        col = _PARAM_IDX[param]
        series = values[:, col]

        cur_u = series[unique_origins]
        lag1_u = series[unique_origins - 1]
        lag3_u = series[unique_origins - 3]
        lag6_u = series[unique_origins - 6]
        lag24_u = series[unique_origins - 24]

        roll_fn = _rolling_nansum if param == "precipitation" else _rolling_nanmean
        r6_u = roll_fn(series, unique_origins, 6)
        r24_u = roll_fn(series, unique_origins, 24)
        r72_u = roll_fn(series, unique_origins, 72)
        rlb_u = roll_fn(series, unique_origins, lb_hours)

        cols.extend(
            [
                cur_u[inv],
                lag1_u[inv],
                lag3_u[inv],
                lag6_u[inv],
                lag24_u[inv],
                (cur_u - lag3_u)[inv],
                (cur_u - lag6_u)[inv],
                (cur_u - lag24_u)[inv],
                series[t1_indices],
                series[t2_indices],
                r6_u[inv],
                r24_u[inv],
                r72_u[inv],
                rlb_u[inv],
            ]
        )

    t_series = values[:, _PARAM_IDX["temperature"]]
    w_series = values[:, _PARAM_IDX["wind_speed"]]
    cols.extend(
        [
            _rolling_nanextrema(t_series, unique_origins, 72, "min")[inv],
            _rolling_nanextrema(t_series, unique_origins, 72, "max")[inv],
            _rolling_nanextrema(t_series, unique_origins, lb_hours, "min")[inv],
            _rolling_nanextrema(t_series, unique_origins, lb_hours, "max")[inv],
            _rolling_nanextrema(w_series, unique_origins, 72, "max")[inv],
            _rolling_nanextrema(w_series, unique_origins, lb_hours, "max")[inv],
        ]
    )

    wdir_rad = np.deg2rad(values[:, _PARAM_IDX["wind_direction"]])
    for comp in (np.sin(wdir_rad), np.cos(wdir_rad)):
        cols.extend(
            [
                comp[unique_origins][inv],
                comp[unique_origins - 3][inv],
                comp[unique_origins - 6][inv],
                comp[unique_origins - 24][inv],
                _rolling_nanmean(comp, unique_origins, 6)[inv],
                _rolling_nanmean(comp, unique_origins, 24)[inv],
            ]
        )

    dew_point = _dew_point_array(t_series, values[:, _PARAM_IDX["humidity"]])
    spread = t_series - dew_point
    dp_cur_u = dew_point[unique_origins]
    sp_cur_u = spread[unique_origins]
    cols.extend(
        [
            dp_cur_u[inv],
            (dp_cur_u - dew_point[unique_origins - 6])[inv],
            (dp_cur_u - dew_point[unique_origins - 24])[inv],
            sp_cur_u[inv],
            (sp_cur_u - spread[unique_origins - 6])[inv],
            _rolling_nanmean(spread, unique_origins, 6)[inv],
        ]
    )

    return np.column_stack(cols)
