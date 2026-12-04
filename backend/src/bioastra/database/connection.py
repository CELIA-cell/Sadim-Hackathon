import sqlite3
from contextlib import contextmanager
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[3]
PROJECT_ROOT = BACKEND_ROOT.parent

DATABASE_DIR = BACKEND_ROOT / "storage"
DATABASE_PATH = DATABASE_DIR / "bioastra.db"


def create_database_directory():
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)


@contextmanager
def get_connection():
    create_database_directory()

    connection = sqlite3.connect(DATABASE_PATH, timeout=5.0)
    connection.row_factory = sqlite3.Row

    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")

        yield connection

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def initialize_database_settings():
    create_database_directory()

    connection = sqlite3.connect(DATABASE_PATH, timeout=5.0)

    try:
        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute("PRAGMA synchronous = NORMAL")
    finally:
        connection.close()