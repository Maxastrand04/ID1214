CREATE TABLE IF NOT EXISTS observation (
    parameter   TEXT    NOT NULL,  -- key in retrieval.Parameters, e.g. "temperature"
    station_id  INTEGER NOT NULL,
    observed_at INTEGER NOT NULL,  -- milliseconds since 1970-01-01 UTC, as SMHI sends it
    value       REAL    NOT NULL,
    quality     TEXT    NOT NULL,  -- SMHI quality code, "G" or "Y"
    PRIMARY KEY (parameter, station_id, observed_at)
);
