"""Configuration, lue dans l'environnement puis dans backend/.env."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    database_url: str = "postgresql+psycopg://localhost:5433/crime_intel"
    raw_data_dir: Path = BACKEND_DIR.parent / "data" / "raw"

    @property
    def boundaries_file(self) -> Path:
        return self.raw_data_dir / "hdx" / "boundaries" / "sen_admin_boundaries.geojson.zip"

    @property
    def population_file(self) -> Path:
        return self.raw_data_dir / "hdx" / "population" / "sen_admpop_2023.xlsx"

    @property
    def incidents_file(self) -> Path:
        return self.raw_data_dir / "incidents_synthetic.csv"

    @property
    def truth_file(self) -> Path:
        return self.raw_data_dir / "incidents_synthetic_truth.csv"


settings = Settings()
