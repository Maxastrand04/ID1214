-- Schema for the dataset used to train the ML model, needs updating if adding or removing a feature.


CREATE TABLE IF NOT EXISTS observation (
    location       TEXT NOT NULL,
    observed_at    TEXT NOT NULL,  -- ISO 8601 UTC timestamp, e.g. "1996-10-01 00:00:00+00:00"
    temperature    REAL NOT NULL,
    precipitation  REAL NOT NULL,
    wind_speed     REAL NOT NULL,
    sunshine       REAL NOT NULL,
    pressure       REAL NOT NULL,
    wind_direction REAL NOT NULL,
    humidity       REAL NOT NULL,
    irradiance     REAL NOT NULL,
    PRIMARY KEY (location, observed_at)
);
