"""Build the wide ML dataset from the long observation table.

Run with: python3 -m src.build_dataset (from the repo root)
Reads data/smhi.db and rewrites data/dataset.db from scratch.
"""

import sqlite3
from contextlib import closing
from pathlib import Path

from src.errors.insert_dataError import DatabaseConnectionError
from src.external.retrieval import Stations

SOURCE_PATH = Path(__file__).parent.parent / "data" / "smhi.db"
DATASET_PATH = Path(__file__).parent.parent / "data" / "dataset.db"
DATASET_SCHEMA_PATH = Path(__file__).parent / "dataset_schema.sql"

# Same names as the keys in retrieval.Parameters, and the same as the feature columns.
FEATURES = (
    "temperature",
    "precipitation",
    "wind_speed",
    "sunshine",
    "pressure",
    "wind_direction",
    "humidity",
    "irradiance",
)

# Seed data is measured around KTH. Other areas will get their own location string.
DATASET_LOCATION = "KTH"

SELECT_OBSERVATIONS = "SELECT parameter, observed_at, value FROM observation"

INSERT_DATASET_ROW = """
    INSERT INTO observation (location, observed_at, temperature, precipitation, wind_speed,
                             sunshine, pressure, wind_direction, humidity, irradiance)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""


def _read_wide_rows():
    """Pivot the long table into one dict of feature values per observed_at.

    Only timestamps that have a value for every feature are returned,
    because every column in the dataset table is NOT NULL.
    """
    values_by_time: dict[int, dict[str, float]] = {}

    try:
        with closing(sqlite3.connect(f"file:{SOURCE_PATH}?mode=ro", uri=True)) as source:
            for parameter, observed_at, value in source.execute(SELECT_OBSERVATIONS):
                values_by_time.setdefault(observed_at, {})[parameter] = value

    except sqlite3.OperationalError as error:
        raise DatabaseConnectionError(
            f"Could not read observations from {SOURCE_PATH}. "
            "Check that the file exists and that seeding has created the observation table. "
            f"SQLite said: {error}"
        ) from error

    complete = [
        (observed_at, values)
        for observed_at, values in sorted(values_by_time.items())
        if all(feature in values for feature in FEATURES)
    ]
    skipped = len(values_by_time) - len(complete)
    print(f"dataset: {len(complete)} complete timestamps, {skipped} skipped as incomplete")
    return complete


def build_dataset() -> None:
    """Replace the dataset table with one wide row per complete timestamp.

    raises:
        DatabaseConnectionError: When the source or dataset database cannot be read or written
    """
    try:
        wide_rows = _read_wide_rows()

        DATASET_PATH.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(DATASET_PATH)) as dataset:
            dataset.execute("DROP TABLE IF EXISTS observation")
            dataset.executescript(DATASET_SCHEMA_PATH.read_text())

            with dataset:
                dataset.executemany(
                    INSERT_DATASET_ROW,
                    (
                        (DATASET_LOCATION, observed_at, *(values[f] for f in FEATURES))
                        for observed_at, values in wide_rows
                    ),
                )

    except sqlite3.Error as error:
        raise DatabaseConnectionError(
            "Could not read or write the dataset database"
        ) from error


if __name__ == "__main__":
    build_dataset()
