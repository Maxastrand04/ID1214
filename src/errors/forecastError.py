class ForecastError(Exception):
    """Base error for defined forecasting validation failures."""


class ForecastHorizonError(ForecastError):
    """The target timestamp is more than 24 hours past the latest observation."""


class InvalidTargetTimeError(ForecastError):
    """The floored target timestamp is not strictly after the latest observation."""


class InsufficientObservationsError(ForecastError):
    """The supplied observations do not cover the required lookback window."""
