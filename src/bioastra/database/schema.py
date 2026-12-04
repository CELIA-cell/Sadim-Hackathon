
from pathlib import Path

from bioastra.database.connection import get_connection


SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def create_schema():
    schema = SCHEMA_PATH.read_text(encoding="utf-8")

    with get_connection() as connection:
        connection.executescript(schema)

    print("Database schema created successfully!")


if __name__ == "__main__":
    create_schema()
