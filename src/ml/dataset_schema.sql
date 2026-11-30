
-- Schema for the dataset used to train the ML model, needs updating if adding or removing a feature.


CREATE TABLE IF NOT EXISTS observation (
    location  INTEGER NOT NULL,
    observed_at TEXT    NOT NULL,  -- ISO 8601 UTC timestamp, e.g. "1996-10-01 00:00:00+00:00"
    temperature   TEXT    NOT NULL,
    humidity   TEXT    NOT NULL,
    wind_speed   TEXT    NOT NULL,
    weather_code   TEXT    NOT NULL,
    cloud_cover   TEXT    NOT NULL,
    sunshine   TEXT    NOT NULL,
    PRIMARY KEY (location, observed_at)
);
