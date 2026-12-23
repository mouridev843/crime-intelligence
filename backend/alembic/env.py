"""Exécution des migrations sur la base définie dans la configuration."""

from alembic import context
from geoalchemy2 import alembic_helpers
from sqlalchemy import create_engine

from crime_intel.db.models import Base
from crime_intel.settings import settings

# Les tests imposent leur propre base avec l'option sqlalchemy.url.
url = context.config.get_main_option("sqlalchemy.url") or settings.database_url

with create_engine(url).connect() as connection:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        # Ignore les tables internes de PostGIS, comme spatial_ref_sys.
        include_object=alembic_helpers.include_object,
    )
    with context.begin_transaction():
        context.run_migrations()
