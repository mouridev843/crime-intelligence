# Architecture

> État : dans `backend/src/crime_intel/`, `synthetic`, `ingestion` (données de référence) et `db` existent. Le reste décrit la cible.

## Vue d'ensemble

Monolithe modulaire : une application Next.js, une API FastAPI, une base PostgreSQL/PostGIS.

```text
Next.js ──HTTP/JSON──> api ──> services ──> db ──> PostgreSQL/PostGIS
                                  │
                                  ├──> ingestion   (CSV → données propres)
                                  ├──> analytics   (statistiques)
                                  ├──> ml          (DBSCAN, HDBSCAN, KDE)
                                  └──> reports     (PDF)
```

## Règles

- `analytics` et `ml` ne connaissent ni HTTP ni SQL : ils reçoivent un DataFrame et renvoient un résultat typé.
- **SQL** : filtres, comptages, jointures spatiales.
- **Python** : clustering, densité, tests statistiques.
- **Frontend** : affichage uniquement.
- L'API ne renvoie que des agrégats et masque les petits effectifs (seuil envisagé : moins de 5).
- L'import de fichiers est protégé par authentification avant toute mise en ligne.

## Structure des dossiers

Chaque dossier est créé quand une phase en a besoin.

```text
crime-intelligence/
├── backend/
│   ├── pyproject.toml
│   ├── alembic/
│   ├── src/crime_intel/
│   │   ├── api/          # routes et schémas Pydantic
│   │   ├── services/     # orchestration métier
│   │   ├── db/           # modèles et requêtes
│   │   ├── ingestion/    # lecture, validation, nettoyage
│   │   ├── synthetic/    # générateur de données
│   │   ├── analytics/
│   │   ├── ml/
│   │   └── reports/
│   ├── sql/              # requêtes d'analyse commentées
│   └── tests/
├── frontend/src/
│   ├── app/              # routes
│   ├── features/         # dashboard, map, imports, analysis
│   ├── components/ui/    # shadcn/ui
│   └── lib/              # client API
├── notebooks/            # expérimentations
├── data/                 # raw/ et processed/, hors Git
├── docs/                 # documentation
└── README.md
```

## Technologies

| Domaine | Outils |
|---|---|
| Frontend | Next.js (App Router), TypeScript, Tailwind CSS, shadcn/ui, React Leaflet, Recharts |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy, GeoAlchemy2, Alembic, psycopg 3 |
| Data et ML | pandas, NumPy, GeoPandas, Shapely, scikit-learn |
| Visualisation hors interface | Matplotlib, Seaborn (notebooks et PDF) |
| Rapports | Jinja2, WeasyPrint |
| Qualité | pytest, Ruff, mypy |

Les raisons de ces choix sont dans [DECISIONS.md](DECISIONS.md), le schéma dans [DATABASE.md](DATABASE.md).
