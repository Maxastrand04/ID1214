from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from src.backend.weather_finder import get_weather_along_trip
from src.errors.journeyError import JourneyError

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8080"],
    allow_methods=["*"],
    allow_headers=["*"]
)

@app.get("/tripWeather")
def get_trip_weather(latitude:float = 59.566807, longitude:float = 17.525569):
    """
    The main endpoint for the API. Run using: {uvicorn src.backend.weather_api:app} in root.
    """
    try:
        trip = get_weather_along_trip(latitude, longitude)
        return trip
    except JourneyError as e:
        raise HTTPException(status_code=e.html_status, detail=e.message)