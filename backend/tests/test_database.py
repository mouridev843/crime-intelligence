import os

from sqlalchemy import create_engine, text

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+psycopg://localhost:5433/crime_intel")


def test_postgis_is_available() -> None:
    engine = create_engine(DATABASE_URL)
    with engine.connect() as connection:
        version = connection.execute(text("SELECT postgis_version()")).scalar_one()

    assert version.startswith("3.")
