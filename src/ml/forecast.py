"""Frozen ML weather forecasting API for the application layer.

Exposes three public classes: Forecaster, ForecastRequest, and WeatherForecast.
Everything else in this module is internal.

Model development can update src/ml/features.py and overwrite src/ml/model.joblib
without changing this interface. A saved joblib bundle may be either a dict or an
object exposing:
    - temperature_model: regressor with .predict(X)
    - precipitation_model: regressor with .predict(X)
    - rain_probability_model: classifier with .predict_proba(X)
    - wind_speed_model: regressor with .predict(X)
    - sunshine_model: regressor with .predict(X)
    - lookback_days (optional int, defaults to 7)

Try a prediction from the repo root:
    uv run --with scikit-learn --with numpy --with joblib python -m src.ml.forecast [hours_ahead]
"""

import sqlite3
import sys
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from src.ml.dataclass import ForecastRequest, WeatherForecast
from src.ml.features import build_features

__all__ = ["Forecaster", "ForecastRequest", "WeatherForecast"]

_MODEL_PATH = Path(__file__).resolve().parent / "model.joblib"

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SMHI_DB_PATH = _REPO_ROOT / "data" / "smhi.db"

_PARAMETERS: tuple[str, ...] = (
    "temperature",
    "precipitation",
    "wind_speed",
    "sunshine",
    "pressure",
    "wind_direction",
    "humidity",
    "irradiance",
)


class Forecaster:
    """Loads a trained forecast bundle and predicts WeatherForecast from a ForecastRequest."""

    def __init__(self, model_path: Path = _MODEL_PATH) -> None:
        self._bundle = _load_bundle(model_path)

    @property
    def lookback_days(self) -> int:
        return int(_bundle_get(self._bundle, "lookback_days", default=7))

    def predict(self, request: ForecastRequest) -> WeatherForecast:
        features = build_features(request, lookback_days=self.lookback_days)
        target_hour = request.target_time.replace(minute=0, second=0, microsecond=0)

        temp_model = _bundle_get(self._bundle, "temperature_model")
        precip_model = _bundle_get(self._bundle, "precipitation_model")
        rain_prob_model = _bundle_get(self._bundle, "rain_probability_model")
        wind_model = _bundle_get(self._bundle, "wind_speed_model")
        sun_model = _bundle_get(self._bundle, "sunshine_model")

        pred_temp = float(temp_model.predict(features)[0])
        pred_precip = float(np.clip(precip_model.predict(features)[0], 0.0, None))
        pred_rain_prob = float(np.clip(_predict_positive_proba(rain_prob_model, features), 0.0, 1.0))
        pred_wind = float(np.clip(wind_model.predict(features)[0], 0.0, None))
        pred_sun = float(np.clip(sun_model.predict(features)[0], 0.0, 3600.0))

        return WeatherForecast(
            target_time=target_hour,
            temperature=pred_temp,
            precipitation=pred_precip,
            rain_probability=pred_rain_prob,
            wind_speed=pred_wind,
            sunshine=pred_sun,
        )


def _load_bundle(model_path: Path) -> Any:
    path = Path(model_path)
    if not path.is_file():
        raise FileNotFoundError(
            f"Trained model bundle not found at {path}. "
            "Train and save model.joblib before running Forecaster."
        )
    return joblib.load(path)


def _bundle_get(bundle: Any, key: str, default: Any = None) -> Any:
    if isinstance(bundle, dict):
        if key in bundle:
            return bundle[key]
        if default is not None:
            return default
        raise KeyError(f"Model bundle is missing required key '{key}'.")
    if hasattr(bundle, key):
        return getattr(bundle, key)
    if default is not None:
        return default
    raise AttributeError(f"Model bundle is missing required attribute '{key}'.")


def _predict_positive_proba(model: Any, features: np.ndarray) -> float:
    proba = model.predict_proba(features)[0]
    classes = getattr(model, "classes_", None)
    if classes is not None:
        class_list = list(classes)
        if 1 in class_list:
            return float(proba[class_list.index(1)])
        if True in class_list:
            return float(proba[class_list.index(True)])
    return float(proba[-1])


def _parse_utc(ts: str) -> datetime:
    dt = datetime.fromisoformat(ts)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _request_from_db(hours_ahead: int, lookback_days: int) -> ForecastRequest:
    """Build a request from the last `lookback_days` of data/smhi.db."""
    rows: dict[str, list[dict[str, Any]]] = {p: [] for p in _PARAMETERS}
    with closing(sqlite3.connect(f"file:{_SMHI_DB_PATH}?mode=ro", uri=True)) as conn:
        (latest_raw,) = conn.execute("SELECT MAX(observed_at) FROM observation").fetchone()
        latest = _parse_utc(latest_raw)
        # One extra day so the window is fully covered even if the newest hour is sparse.
        cutoff = latest - timedelta(days=lookback_days + 1)
        query = (
            "SELECT parameter, observed_at, value FROM observation "
            "WHERE observed_at >= ? ORDER BY observed_at ASC"
        )
        for param, obs_at, val in conn.execute(query, (cutoff.isoformat(sep=" "),)):
            if param in rows:
                rows[param].append({"date": _parse_utc(obs_at), "value": val})

    return ForecastRequest(target_time=latest + timedelta(hours=hours_ahead), **rows)


def main() -> None:
    hours_ahead = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    forecaster = Forecaster()
    request = _request_from_db(hours_ahead, forecaster.lookback_days)
    fc = forecaster.predict(request)

    print(f"Model:            {_MODEL_PATH.name} ({forecaster.lookback_days}d lookback)")
    print(f"Target time:      {fc.target_time.isoformat()} ({hours_ahead}h ahead)")
    print(f"Temperature:      {fc.temperature:.1f} C")
    print(f"Precipitation:    {fc.precipitation:.2f} mm/h")
    print(f"Rain probability: {fc.rain_probability * 100:.0f}%")
    print(f"Wind speed:       {fc.wind_speed:.1f} m/s")
    print(f"Sunshine:         {fc.sunshine / 60:.0f} min/h")


if __name__ == "__main__":
    main()
