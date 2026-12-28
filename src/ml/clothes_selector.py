"""Rule-based system that translates a WeatherForecast into one clothing option.

Exposes:
    clothes_selector(forecast: WeatherForecast) -> str
    RULES

clothing codes:
    winter_coat
    rain_coat
    light_jacket
    sweater
    tshirt
    bathing_suit
"""

import math
from typing import Any
from src.ml.dataclass import WeatherForecast

__all__ = ["RULES", "clothes_selector"]

# Evaluated top to bottom; the first matching rule wins.
RULES: list[dict[str, Any]] = [
    {
        "name": "Freezing air temperature",
        "conditions": {"temperature": {"<=": 0.0}},
        "clothing": "winter_coat",
        "explanation": "Air temperature is at or below 0 C.",
    },
    {
        "name": "Freezing feels-like temperature",
        "conditions": {"feels_like": {"<=": 0.0}},
        "clothing": "winter_coat",
        "explanation": "Wind chill brings the feels-like temperature to or below 0 C.",
    },
    {
        "name": "Likely rain",
        "conditions": {
            "expected_precipitation": {">=": 0.2},
            "rain_probability": {">=": 0.4},
        },
        "clothing": "rain_coat",
        "explanation": "Rain probability and expected precipitation are high enough for a rain coat.",
    },
    {
        "name": "Moderate rain chance",
        "conditions": {"rain_probability": {">": 0.15}},
        "clothing": "light_jacket",
        "explanation": "Rain probability is over 15%, so a light jacket is safer than lighter layers.",
    },
    {
        "name": "Cool weather",
        "conditions": {"feels_like": {"<": 12.0}},
        "clothing": "light_jacket",
        "explanation": "Feels-like temperature is under 12 C.",
    },
    {
        "name": "Mild weather",
        "conditions": {"feels_like": {"<": 18.0}},
        "clothing": "sweater",
        "explanation": "Feels-like temperature is under 18 C.",
    },
    {
        "name": "Hot and sunny",
        "conditions": {
            "feels_like": {">=": 25.0},
            "sunshine": {">=": 1800.0},
            "rain_probability": {"<=": 0.15},
        },
        "clothing": "bathing_suit",
        "explanation": "Feels-like temperature is at least 25 C with strong sunshine and low rain chance.",
    },
    {
        "name": "Warm default",
        "conditions": {},
        "clothing": "tshirt",
        "explanation": "Warm weather without strong rain or sunny beach conditions.",
    },
]


def _feels_like(temperature: float, wind_speed: float) -> float:
    """
    Calculate feels-like temperature in Celsius using standard wind chill.

    Taken from SMHI: https://www.smhi.se/kunskapsbanken/meteorologi/vind/vindens-kyleffekt

    """
    if temperature <= 10.0 and wind_speed >= 1.34:
        wind_kmh = wind_speed * 3.6
        chill = (
            13.12
            + 0.6215 * temperature
            - 11.37 * (wind_kmh ** 0.16)
            + 0.3965 * temperature * (wind_kmh ** 0.16)
        )
        return min(temperature, chill)
    return temperature


def _build_metrics(forecast: WeatherForecast) -> dict[str, float]:
    """Compute the numeric values checked against RULES."""
    return {
        "temperature": forecast.temperature,
        "feels_like": _feels_like(forecast.temperature, forecast.wind_speed),
        "precipitation": forecast.precipitation,
        "rain_probability": forecast.rain_probability,
        "expected_precipitation": forecast.precipitation * forecast.rain_probability,
        "wind_speed": forecast.wind_speed,
        "sunshine": forecast.sunshine,
    }


def _rule_matches(rule: dict[str, Any], metrics: dict[str, float]) -> bool:
    """Return True if all numeric bounds in rule['conditions'] hold."""
    for field, bounds in rule["conditions"].items():
        value = metrics[field]
        if math.isnan(value):
            return False
        for op, bound in bounds.items():
            if op == ">=":
                if not (value >= bound):
                    return False
            elif op == "<=":
                if not (value <= bound):
                    return False
            elif op == ">":
                if not (value > bound):
                    return False
            elif op == "<":
                if not (value < bound):
                    return False
            else:
                raise ValueError(f"Unknown comparison operator: {op!r}")
    return True


def clothes_selector(forecast: WeatherForecast) -> str:
    """
        Return a single lowercase clothing key for the given WeatherForecast. defaults to
        tshirt if no other rule matches.

        params:
            WeatherForecast the output of the ML model.

        returns:
            tshirt or bathing_suit or sweater or light_jacket or rain_coat or winter_coat
    """
    metrics = _build_metrics(forecast)

    for rule in RULES:
        if _rule_matches(rule, metrics):
            return rule["clothing"]

    return "tshirt"
