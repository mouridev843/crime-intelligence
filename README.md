# Crime Intelligence

Plateforme d'analyse statistique et géospatiale d'incidents, avec Dakar comme premier terrain.

> **Toutes les données d'incidents sont synthétiques.** Positions, volumes et horaires sont inventés. Rien ici ne décrit la criminalité réelle de Dakar ni d'un de ses quartiers.

Projet en cours : la base, l'import CSV, l'API, le tableau de bord, la carte, les regroupements spatiaux et l'analyse temporelle fonctionnent ; les rapports et la mise en ligne restent à faire. Voir [l'état du développement](docs/DEVELOPMENT_STATUS.md).

## Installation (macOS)

Prérequis : Python 3.15, Node.js 26 et Homebrew.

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
.venv/bin/python -m crime_intel.services.seed   # charge la base
```

**4. Frontend**, depuis la racine :

```bash
cd frontend
npm install
```

## Installation (Windows)

> Le projet est développé sur macOS. Ces étapes n'ont pas encore été testées sur une machine Windows.

Prérequis : [Python 3.15](https://www.python.org/downloads/windows/) et [Node.js 26](https://nodejs.org/). Toutes les commandes se lancent dans PowerShell.

**1. Base de données**, sur le port 5433 :

1. Installez PostgreSQL 18 avec l'[installateur EDB](https://www.postgresql.org/download/windows/). Choisissez le port **5433** et notez le mot de passe de l'utilisateur `postgres`.
2. À la fin, ouvrez Stack Builder et installez PostGIS depuis « Spatial Extensions ».
3. Créez la base :

```powershell
& "C:\Program Files\PostgreSQL\18\bin\createdb.exe" -U postgres -p 5433 crime_intel
```

**2. Données de référence**, depuis la racine :

```powershell
New-Item -ItemType Directory -Force data/raw/hdx/boundaries, data/raw/hdx/population
curl.exe -fL -o data/raw/hdx/boundaries/sen_admin_boundaries.geojson.zip https://data.humdata.org/dataset/bd9bc484-155d-41a3-87cf-064310a94492/resource/38c3e67c-5cb1-42c9-942c-147ba54c2871/download/sen_admin_boundaries.geojson.zip
curl.exe -fL -o data/raw/hdx/population/sen_admpop_2023.xlsx https://data.humdata.org/dataset/c686be28-1858-44e9-a44b-598ce32ca20b/resource/ea843806-5922-49f8-a3ed-e2879973ac73/download/sen_admpop_2023.xlsx
```

**3. Connexion à la base** : créez le fichier `backend/.env` avec cette ligne, en remplaçant `MOT_DE_PASSE`. Ce fichier est ignoré par Git. Un caractère spécial doit être encodé (`@` devient `%40`).

```text
DATABASE_URL=postgresql+psycopg://postgres:MOT_DE_PASSE@localhost:5433/crime_intel
```

**4. Backend :**

```powershell
cd backend
py -3.15 -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev,notebook]"
.venv\Scripts\alembic upgrade head
.venv\Scripts\python -m crime_intel.synthetic
.venv\Scripts\python -m crime_intel.services.seed
```

**5. Frontend**, depuis la racine :

```powershell
cd frontend
npm install
```

Si PowerShell refuse d'exécuter `npm`, utilisez `npm.cmd`.

## Lancer l'application

Sous Windows, remplacez `.venv/bin/` par `.venv\Scripts\` dans toutes les commandes qui suivent.

Dans un premier terminal, l'API :

```bash
cd backend
.venv/bin/uvicorn crime_intel.api.main:app --reload
```

Dans un second, l'interface :

```bash
cd frontend
npm run dev
```

- Tableau de bord : http://localhost:3000
- Rythmes (heures, jours, mois) : http://localhost:3000/temps
- Carte : http://localhost:3000/carte (connexion Internet nécessaire pour le fond OpenStreetMap)
- Documentation interactive de l'API : http://localhost:8000/docs

## Contrôles

Depuis `frontend/` : `npm run lint`, `npm run typecheck` et `npm run build`. Après une modification de l'API, `npm run types` régénère les types TypeScript (API démarrée).

Depuis `backend/` :

```bash
.venv/bin/pytest
.venv/bin/ruff check .
.venv/bin/mypy
```

Les tests utilisent une base séparée, `crime_intel_test`, recréée à chaque exécution.

## Importer un fichier CSV

Depuis `backend/` :

```bash
.venv/bin/python -m crime_intel.cli import fichier.csv --source nom-du-fournisseur --dry-run
.venv/bin/python -m crime_intel.cli history
```

`--dry-run` contrôle le fichier sans rien enregistrer ; retirez-le pour importer. Le format attendu est décrit dans [docs/IMPORT.md](docs/IMPORT.md). Un fichier d'exemple volontairement sale se trouve dans `tests/fixtures/incidents_dirty.csv`.

## Contrôler les analyses face à la vérité connue

Depuis `backend/` :

```bash
.venv/bin/python -m crime_intel.ml          # regroupements spatiaux
.venv/bin/python -m crime_intel.analytics   # rythmes temporels
```

Les résultats et leurs limites sont commentés dans [docs/CLUSTERING.md](docs/CLUSTERING.md) et [docs/TEMPORAL.md](docs/TEMPORAL.md).

## Requêtes d'analyse

Le dossier [backend/sql](backend/sql) contient 10 requêtes commentées. Exemple, depuis `backend/` :

```bash
/opt/homebrew/opt/postgresql@18/bin/psql -p 5433 -d crime_intel -f sql/04_density_by_department.sql
```

Sous Windows :

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -p 5433 -d crime_intel -f sql/04_density_by_department.sql
```

## Documentation

- [Contexte et règles de responsabilité](docs/PROJECT_CONTEXT.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Base de données](docs/DATABASE.md)
- [Import CSV](docs/IMPORT.md)
- [Regroupements spatiaux](docs/CLUSTERING.md)
- [Analyse temporelle](docs/TEMPORAL.md)
- [Décisions techniques](docs/DECISIONS.md)

## Sources

- **Limites administratives** : gouvernement du Sénégal et OCHA, [COD-AB Sénégal](https://data.humdata.org/dataset/cod-ab-sen), CC BY-IGO.
- **Population par région (2022)** : ANSD et OCHA, [COD-PS Sénégal](https://data.humdata.org/dataset/cod-ps-sen), CC BY-IGO.
