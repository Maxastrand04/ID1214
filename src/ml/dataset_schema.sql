
-- Schema for the dataset used to train the ML model, needs updating if adding or removing a feature.


CREATE TABLE IF NOT EXISTS observation (
    location  INTEGER NOT NULL,
    observed_at INTEGER NOT NULL,  -- milliseconds since 1970-01-01 UTC, as SMHI sends it
    temperature   TEXT    NOT NULL,
    humidity   TEXT    NOT NULL,
    wind_speed   TEXT    NOT NULL,
    weather_code   TEXT    NOT NULL,
    cloud_cover   TEXT    NOT NULL,
    sunshine   TEXT    NOT NULL,
    PRIMARY KEY (location, observed_at)
);
