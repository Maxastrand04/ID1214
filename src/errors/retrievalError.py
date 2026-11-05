class InvalidParameterError(ValueError):
    """The parameter name is not a key in Parameters."""


class APIError(Exception):
    """The request to the SMHI API failed or returned unusable data."""
