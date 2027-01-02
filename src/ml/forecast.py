"""Frozen ML weather forecasting API for the application layer.

Exposes three public classes: Forecaster, ForecastRequest, and WeatherForecast.
Everything else in this module is internal.

Model development can update src/ml/features.py, save a new x.y.z model under
src/ml/models/, and update DEFAULT_MODEL_VERSION without changing this interface.
A saved joblib bundle may be either a dict or an object exposing:
    - temperature_model: regressor with .predict(X)
    - precipitation_model: regressor with .predict(X)
    - rain_probability_model: classifier with .predict_proba(X)
    - wind_speed_model: regressor with .predict(X)
    - sunshine_model: regressor with .predict(X)
    - lookback_days (optional int, defaults to 7)
    - feature_names (optional sequence of str, checked against features.py on load)

Try a prediction from the repo root:
    .venv/bin/python -m src.ml.forecast [hours_ahead] [--version 1.0.0]
"""

import argparse
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
import sqlite3
from typing import Any

import joblib
import numpy as np

from src.ml.clothes_selector import clothes_selector
from src.ml.dataclass import ForecastRequest, WeatherForecast
from src.ml.features import build_features, feature_names

__all__ = ["DEFAULT_MODEL_VERSION", "Forecaster", "ForecastRequest", "WeatherForecast"]

DEFAULT_MODEL_VERSION = "1.1.0"

_MODELS_DIR = Path(__file__).resolve().parent / "models"
_VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")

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
    """Loads a versioned forecast bundle and predicts WeatherForecast from a ForecastRequest."""

    def __init__(
        self,
        version: str = DEFAULT_MODEL_VERSION,
        model_path: Path | None = None,
    ) -> None:
        resolved_path = Path(model_path) if model_path is not None else _version_to_path(version)
        self._model_path = resolved_path
        self._bundle = _load_bundle(resolved_path)
        self._version = str(_bundle_get(self._bundle, "version", default=version))
        _validate_bundle_features(self._bundle, self.lookback_days, self._version)

    @property
    def version(self) -> str:
        return self._version

    @property
    def model_path(self) -> Path:
        return self._model_path

    @property
    def lookback_days(self) -> int:
        return int(_bundle_get(self._bundle, "lookback_days", default=7))

    def predict(self, request: ForecastRequest) -> str:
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

        clothing = clothes_selector(
            WeatherForecast(
                target_time=target_hour,
                temperature=pred_temp,
                precipitation=pred_precip,
                rain_probability=pred_rain_prob,
                wind_speed=pred_wind,
                sunshine=pred_sun,
            )
        )

        return clothing


def _version_to_path(version: str) -> Path:
    if not _VERSION_RE.match(version):
        raise ValueError(
            f"Invalid model version '{version}'. Expected 'x.y.z' format such as '1.0.0'."
        )
    return _MODELS_DIR / f"{version}.joblib"


def _load_bundle(model_path: Path) -> Any:
    path = Path(model_path)
    if not path.is_file():
        raise FileNotFoundError(
            f"Trained model bundle not found at {path}. "
            "Train and save a versioned model with `python -m src.ml.train` first."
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


def _validate_bundle_features(bundle: Any, lookback_days: int, version: str) -> None:
    saved_names = _bundle_get(bundle, "feature_names", default=())
    if not saved_names:
        return
    saved_tuple = tuple(saved_names)
    current_tuple = feature_names(lookback_days)
    if saved_tuple != current_tuple:
        raise ValueError(
            f"Model version '{version}' expects {len(saved_tuple)} features, "
            f"which does not match current src/ml/features.py ({len(current_tuple)} features). "
            "Update DEFAULT_MODEL_VERSION or train a model for the current feature vector."
        )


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
    parser = argparse.ArgumentParser(description="Run a smoke forecast from data/smhi.db.")
    parser.add_argument("hours_ahead", nargs="?", type=int, default=1)
    parser.add_argument("--version", type=str, default=DEFAULT_MODEL_VERSION)
    args = parser.parse_args()

    forecaster = Forecaster(version=args.version)
    request = _request_from_db(args.hours_ahead, forecaster.lookback_days)
    fc = forecaster.predict(request)

    print(
        f"Model:            {forecaster.version} ({forecaster.model_path.name}, "
        f"{forecaster.lookback_days}d lookback)"
    )
    print(f"Target time:      {fc.target_time.isoformat()} ({args.hours_ahead}h ahead)")
    print(f"Temperature:      {fc.temperature:.1f} C")
    print(f"Precipitation:    {fc.precipitation:.2f} mm/h")
    print(f"Rain probability: {fc.rain_probability * 100:.0f}%")
    print(f"Wind speed:       {fc.wind_speed:.1f} m/s")
    print(f"Sunshine:         {fc.sunshine / 60:.0f} min/h")


if __name__ == "__main__":
    main()
