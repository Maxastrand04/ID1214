CREATE TABLE IF NOT EXISTS observation (
    parameter   TEXT    NOT NULL,  -- key in retrieval.Parameters, e.g. "temperature"
    station_id  INTEGER NOT NULL,
    observed_at TEXT    NOT NULL,  -- ISO 8601 UTC timestamp, e.g. "1996-10-01 00:00:00+00:00"
    value       REAL    NOT NULL,
    quality     TEXT    NOT NULL,  -- SMHI quality code, "G" or "Y"
    PRIMARY KEY (parameter, station_id, observed_at)
);
