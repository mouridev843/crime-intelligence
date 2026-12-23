# Crime Intelligence

Plateforme d'analyse statistique et géospatiale d'incidents, avec Dakar comme premier terrain.

> **Toutes les données d'incidents sont synthétiques.** Positions, volumes et horaires sont inventés. Rien ici ne décrit la criminalité réelle de Dakar ni d'un de ses quartiers.

Projet en cours : la base de données et les données synthétiques sont prêtes, l'API et l'interface ne sont pas encore développées. Voir [l'état du développement](docs/DEVELOPMENT_STATUS.md).

## Installation (macOS)

Prérequis : Python 3.15 et Homebrew.

**1. Base de données**, sur le port 5433 :

```bash
brew install postgresql@18 postgis
sed -i '' -E 's/^#?port = 5432/port = 5433/' /opt/homebrew/var/postgresql@18/postgresql.conf
brew services run postgresql@18
/opt/homebrew/opt/postgresql@18/bin/createdb -p 5433 crime_intel
```

**2. Données de référence** (limites administratives et population) :

```bash
mkdir -p data/raw/hdx/boundaries data/raw/hdx/population
curl -fL -o data/raw/hdx/boundaries/sen_admin_boundaries.geojson.zip https://data.humdata.org/dataset/bd9bc484-155d-41a3-87cf-064310a94492/resource/38c3e67c-5cb1-42c9-942c-147ba54c2871/download/sen_admin_boundaries.geojson.zip
curl -fL -o data/raw/hdx/population/sen_admpop_2023.xlsx https://data.humdata.org/dataset/c686be28-1858-44e9-a44b-598ce32ca20b/resource/ea843806-5922-49f8-a3ed-e2879973ac73/download/sen_admpop_2023.xlsx
```

**3. Backend :**

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -e '.[dev,notebook]'
.venv/bin/alembic upgrade head              # crée les tables
.venv/bin/python -m crime_intel.synthetic   # génère les incidents
.venv/bin/python -m crime_intel.db.seed     # charge la base
```

## Contrôles

Depuis `backend/` :

```bash
.venv/bin/pytest
.venv/bin/ruff check .
.venv/bin/mypy
```

Les tests utilisent une base séparée, `crime_intel_test`, recréée à chaque exécution.

## Requêtes d'analyse

Le dossier [backend/sql](backend/sql) contient 10 requêtes commentées. Exemple, depuis `backend/` :

```bash
/opt/homebrew/opt/postgresql@18/bin/psql -p 5433 -d crime_intel -f sql/04_density_by_department.sql
```

## Documentation

- [Contexte et règles de responsabilité](docs/PROJECT_CONTEXT.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Base de données](docs/DATABASE.md)
- [Décisions techniques](docs/DECISIONS.md)

## Sources

- **Limites administratives** : gouvernement du Sénégal et OCHA, [COD-AB Sénégal](https://data.humdata.org/dataset/cod-ab-sen), CC BY-IGO.
- **Population par région (2022)** : ANSD et OCHA, [COD-PS Sénégal](https://data.humdata.org/dataset/cod-ps-sen), CC BY-IGO.
