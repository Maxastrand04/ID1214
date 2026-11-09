
class DatabaseConnectionError(Exception):
    """Unable to connect to database"""

class EmptyParameterDictError(Exception):
    """No parameters exist in Dict, Unable to fetch data."""
