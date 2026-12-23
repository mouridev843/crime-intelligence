from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Connection, Engine, create_engine, make_url, text

from crime_intel.settings import BACKEND_DIR, settings

TEST_DATABASE = "crime_intel_test"


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    """Base de test recréée à chaque session : la base de travail n'est jamais modifiée."""
    server = make_url(settings.database_url)
    admin = create_engine(server.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f"DROP DATABASE IF EXISTS {TEST_DATABASE}"))
        connection.execute(text(f"CREATE DATABASE {TEST_DATABASE}"))

    url = server.set(database=TEST_DATABASE)
    test_engine = create_engine(url)
    command.upgrade(alembic_config(test_engine), "head")
    yield test_engine
    test_engine.dispose()


@pytest.fixture
def connection(engine: Engine) -> Iterator[Connection]:
    """Connexion dont les écritures sont annulées à la fin du test."""
    with engine.connect() as connection:
        transaction = connection.begin()
        yield connection
        transaction.rollback()


def alembic_config(engine: Engine) -> Config:
    config = Config(BACKEND_DIR / "alembic.ini")
    config.set_main_option(
        "sqlalchemy.url", engine.url.render_as_string(hide_password=False).replace("%", "%%")
    )
    return config
