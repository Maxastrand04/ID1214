"""Data containers shared by the ML forecasting modules.

Exposes two public classes: ForecastRequest and WeatherForecast.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

__all__ = ["ForecastRequest", "WeatherForecast"]


@dataclass
class ForecastRequest:
    target_time: datetime
    temperature: list[dict[str, Any]]
    humidity: list[dict[str, Any]]
    wind_speed: list[dict[str, Any]]
    weather_code: list[dict[str, Any]]
    cloud_cover: list[dict[str, Any]]
    sunshine: list[dict[str, Any]]


@dataclass
class WeatherForecast:
    target_time: datetime
    temperature: float
    wind_speed: float
    sunshine: float
    condition: str
