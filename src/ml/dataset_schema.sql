-- Schema for the wide dataset used to train the ML model.
-- Measurement columns are nullable so partial timestamps are preserved as NULL.


CREATE TABLE IF NOT EXISTS observation (
    location       TEXT NOT NULL,
    observed_at    TEXT NOT NULL,  -- ISO 8601 UTC timestamp, e.g. "1996-10-01 00:00:00+00:00"
    temperature    REAL,
    precipitation  REAL,
    wind_speed     REAL,
    sunshine       REAL,
    pressure       REAL,
    wind_direction REAL,
    humidity       REAL,
    irradiance     REAL,
    PRIMARY KEY (location, observed_at)
);
