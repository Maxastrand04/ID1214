"""Build the wide ML dataset from the long observation table.

Run with: python3 -m src.ml.build_dataset (from the repo root)
Reads data/smhi.db and rewrites data/dataset.db from scratch.
"""

import sqlite3
from contextlib import closing
from pathlib import Path

from src.errors.insert_dataError import DatabaseConnectionError

_REPO_ROOT = Path(__file__).resolve().parents[2]
SOURCE_PATH = _REPO_ROOT / "data" / "smhi.db"
DATASET_PATH = _REPO_ROOT / "data" / "dataset.db"
DATASET_SCHEMA_PATH = Path(__file__).resolve().parent / "dataset_schema.sql"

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

    All timestamps that have at least one selected feature are returned,
    leaving missing parameters absent so they are stored as NULL.
    """
    values_by_time: dict[str, dict[str, float]] = {}
    feature_set = set(FEATURES)

    try:
        with closing(sqlite3.connect(f"file:{SOURCE_PATH}?mode=ro", uri=True)) as source:
            for parameter, observed_at, value in source.execute(SELECT_OBSERVATIONS):
                if parameter in feature_set:
                    values_by_time.setdefault(observed_at, {})[parameter] = value

    except sqlite3.OperationalError as error:
        raise DatabaseConnectionError(
            f"Could not read observations from {SOURCE_PATH}. "
            "Check that the file exists and that seeding has created the observation table. "
            f"SQLite said: {error}"
        ) from error

    rows = sorted(values_by_time.items())
    complete_count = sum(1 for _, values in rows if len(values) == len(FEATURES))
    partial_count = len(rows) - complete_count
    print(f"dataset: {len(rows)} timestamps ({complete_count} complete, {partial_count} partial)")
    return rows


def build_dataset() -> None:
    """Replace the dataset table with one wide row per timestamp.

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
                        (DATASET_LOCATION, observed_at, *(values.get(f) for f in FEATURES))
                        for observed_at, values in wide_rows
                    ),
                )

    except sqlite3.Error as error:
        raise DatabaseConnectionError(
            "Could not read or write the dataset database"
        ) from error


if __name__ == "__main__":
    build_dataset()
