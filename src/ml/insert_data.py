"""Download all SMHI observations and store them in a local SQLite database.

Run with: python3 -m src.ml.insert_data (from the repo root)
Safe to re-run: readings that are already stored get updated, not duplicated.
"""

import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from src.errors.insert_dataError import DatabaseConnectionError, EmptyParameterDictError
from src.external.retrieval import Parameters, retrieve_archive, retrieve_data

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"
DATABASE_PATH = Path(__file__).resolve().parents[2] / "data" / "smhi.db"
MIN_OBSERVED_AT = datetime(1996, 10, 1, tzinfo=timezone.utc)

UPSERT_OBSERVATION = """
    INSERT INTO observation (parameter, station_id, observed_at, value, quality)
    VALUES (?, ?, ?, ?, ?)
    ON CONFLICT (parameter, station_id, observed_at)
    DO UPDATE SET value = excluded.value, quality = excluded.quality
"""


def _connect(database_path=DATABASE_PATH):
    """Open the database, creating the file and the table if they don't exist."""
    Path(database_path).parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.executescript(SCHEMA_PATH.read_text())
    return connection


def insert_observations(connection, parameter_name, rows):
    """Upsert rows shaped like the ones retrieve_data and retrieve_archive return."""
    _, station_id = Parameters[parameter_name]
    connection.executemany(
        UPSERT_OBSERVATION,
        (
            (parameter_name, station_id, row["date"].isoformat(" "), float(row["value"]), row["quality"])
            for row in rows
            if row["date"] >= MIN_OBSERVED_AT and row["value"] not in (None, "")
        ),
    )

def insert_parameter(parameter_name):
    """
        insert athe full data of a parameter into the database. The parameter
        needs to exist in `Parameters`in order to be able to be added.

        args:
            parameter_name: key-value from Parameters list

        returns:
            none

        raises:
            DatabaseConnectionError
    """
    recent = retrieve_data(parameter_name, "latest-months")
    archive = retrieve_archive(parameter_name)

    try:
        with closing(_connect()) as connection:
            insert_observations(connection, parameter_name, recent)
            insert_observations(connection, parameter_name, archive)

    except sqlite3.Error as error:
        raise DatabaseConnectionError(
            "Could not connect to database"
        ) from error

def seed_long_dataset():
    """
        Used to seed an empty database with SMHI data from the API.
        This is the `long` list version where every row has exactly
        one parameter value.

        The `wide` list gets built from the data in the long list database.

        args:
            none

        return:
            none

        raises:
            EmptyParameterDictError
            DatabaseConnectionError
    """

    if not Parameters:
        raise EmptyParameterDictError("Parameters is empty, nothing to fetch.")

    try:
        with closing(_connect()) as connection:
            for parameter_name in Parameters:
                recent = retrieve_data(parameter_name, "latest-months")
                archive = retrieve_archive(parameter_name)

                # The archive goes last so its corrected values replace the
                # recent ones wherever the two periods overlap.
                with connection:
                    insert_observations(connection, parameter_name, recent)
                    insert_observations(connection, parameter_name, archive)

                print(f"{parameter_name}: {len(recent)} recent, {len(archive)} archive rows")

    except sqlite3.Error as error:
        raise DatabaseConnectionError(
            "Could not connect to database"
        ) from error

if __name__ == "__main__":
    with closing(_connect()) as connection:
        connection.execute("DROP TABLE IF EXISTS observation")
        connection.commit()
    seed_long_dataset()

    #to query the database run:
        # sqlite3 data/smhi.db
