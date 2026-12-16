from dataclasses import dataclass

@dataclass
class JourneyError(Exception):
    """Error with the SL journey fetching"""
    message:str
    html_status:int = 400
    def __post_init__(self):
        super().__init__(self.message)