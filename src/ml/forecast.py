"""ML weather forecasting API for the application layer.

Exposes three public classes: Forecaster, ForecastRequest, and WeatherForecast.
Everything else in this module is internal.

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

# Temporary: the bundle trained by the prototype TUI. Swap for a real model.joblib later.
_PROTOTYPE_DIR = Path(__file__).resolve().parent / "prototype"
_MODEL_PATH = _PROTOTYPE_DIR / "PROTOTYPE_MODEL_wipe_me.joblib"

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SMHI_DB_PATH = _REPO_ROOT / "data" / "smhi.db"

_PARAMETERS: tuple[str, ...] = (
    "temperature",
    "humidity",
    "wind_speed",
    "weather_code",
    "cloud_cover",
    "sunshine",
)


class Forecaster:
    def __init__(self, model_path: Path = _MODEL_PATH) -> None:
        self._bundle = _load_bundle(model_path)

    @property
    def lookback_days(self) -> int:
        return int(getattr(self._bundle, "lookback_days", 7))

    def predict(self, request: ForecastRequest) -> WeatherForecast:
        features = build_features(request, lookback_days=self.lookback_days)
        target_hour = request.target_time.replace(minute=0, second=0, microsecond=0)

        pred_temp = float(self._bundle.temperature_model.predict(features)[0])
        pred_wind = float(np.clip(self._bundle.wind_speed_model.predict(features)[0], 0.0, None))
        pred_sun = float(np.clip(self._bundle.sunshine_model.predict(features)[0], 0.0, 3600.0))
        pred_cond = str(self._bundle.condition_model.predict(features)[0])

        return WeatherForecast(
            target_time=target_hour,
            temperature=pred_temp,
            wind_speed=pred_wind,
            sunshine=pred_sun,
            condition=pred_cond,
        )


def _load_bundle(model_path: Path) -> Any:
    # The prototype pickled its ForecastBundle as `pipeline.ForecastBundle`,
    # so unpickling needs the prototype folder on the import path.
    if str(_PROTOTYPE_DIR) not in sys.path:
        sys.path.insert(0, str(_PROTOTYPE_DIR))
    return joblib.load(model_path)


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

    print(f"Model:       {_MODEL_PATH.name} ({forecaster.lookback_days}d lookback)")
    print(f"Target time: {fc.target_time.isoformat()} ({hours_ahead}h ahead)")
    print(f"Temperature: {fc.temperature:.1f} C")
    print(f"Wind speed:  {fc.wind_speed:.1f} m/s")
    print(f"Sunshine:    {fc.sunshine / 60:.0f} min/h")
    print(f"Condition:   {fc.condition}")


if __name__ == "__main__":
    main()
