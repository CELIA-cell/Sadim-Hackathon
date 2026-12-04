from bioastra.database.connection import (
    DATABASE_PATH,
    get_connection,
    initialize_database_settings,
)


def test_database_connection():
    initialize_database_settings()

    with get_connection() as connection:
        result = connection.execute(
            "SELECT sqlite_version()"
        ).fetchone()

        assert result is not None
        assert result[0] is not None

    assert DATABASE_PATH.exists()


if __name__ == "__main__":
    test_database_connection()
    print("Database connection successful!")