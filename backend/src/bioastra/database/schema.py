
from pathlib import Path

from bioastra.database.connection import get_connection


SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def migrate_database(connection):
    """Apply database changes without deleting existing data."""

    # Read the columns that currently exist in the table.
    columns = connection.execute(
        "PRAGMA table_info(dtn_live_messages)"
    ).fetchall()

    existing_columns = {
        column["name"] for column in columns
    }

    # Migration 1: Add ACK status if it doesn't exist.
    if "ack_status" not in existing_columns:
        connection.execute("""
            ALTER TABLE dtn_live_messages
            ADD COLUMN ack_status TEXT NOT NULL DEFAULT 'PENDING'
            CHECK (ack_status IN ('PENDING', 'LOST', 'RECEIVED'))
        """)
        print("Migration applied: ack_status added.")

    # Migration 2: Add ACK transmission tracking if it doesn't exist.
    if "ack_attempt_count" not in existing_columns:
        connection.execute("""
            ALTER TABLE dtn_live_messages
            ADD COLUMN ack_attempt_count INTEGER
        """)
        print("Migration applied: ack_attempt_count added.")


def create_schema():
    schema = SCHEMA_PATH.read_text(encoding="utf-8")

    with get_connection() as connection:
        connection.executescript(schema)
        migrate_database(connection)

    print("Database schema created successfully!")


if __name__ == "__main__":
    create_schema()
