"""Frozen data containers shared by the ML forecasting and application layers.

Exposes two public classes: ForecastRequest and WeatherForecast.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

__all__ = ["ForecastRequest", "WeatherForecast"]


@dataclass
class ForecastRequest:
    """Recent hourly SMHI observations for the 8 selected parameters and a target timestamp."""

    target_time: datetime
    temperature: list[dict[str, Any]]
    precipitation: list[dict[str, Any]]
    wind_speed: list[dict[str, Any]]
    sunshine: list[dict[str, Any]]
    pressure: list[dict[str, Any]]
    wind_direction: list[dict[str, Any]]
    humidity: list[dict[str, Any]]
    irradiance: list[dict[str, Any]]


@dataclass
class WeatherForecast:
    """Predicted weather at target_time for the clothing decision tree.

    Units:
        temperature: degrees Celsius
        precipitation: mm/h (>= 0.0)
        rain_probability: probability of precipitation >= 0.2 mm/h, in [0.0, 1.0]
        wind_speed: m/s (>= 0.0)
        sunshine: seconds of sunshine in the target hour, in [0.0, 3600.0]
    """

    target_time: datetime
    temperature: float
    precipitation: float
    rain_probability: float
    wind_speed: float
    sunshine: float
