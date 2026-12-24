# Architecture

> État : dans `backend/src/crime_intel/`, `synthetic`, `ingestion`, `db`, `services`, `analytics`, `ml`, `api` et `cli.py` existent. Côté frontend, `features/dashboard`, `features/map`, `features/temporal` et `features/filters` existent. Le reste décrit la cible.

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

- `analytics` et `ml` ne connaissent ni HTTP ni SQL : ils reçoivent des données en mémoire (tableau NumPy ou DataFrame) et renvoient un résultat typé.
- **SQL** : filtres, comptages, jointures spatiales.
- **Python** : clustering, densité, tests statistiques.
- **Frontend** : affichage uniquement.
- L'API ne renvoie que des agrégats et masque les petits effectifs (de 1 à 4), avec les taux qui permettraient de les recalculer.
- L'import de fichiers est protégé par authentification avant toute mise en ligne.

## Du navigateur à la base

1. Les filtres sont dans l'URL : une vue se partage par un lien.
2. Next.js lit l'URL et appelle l'API **depuis le serveur**. Le navigateur ne contacte jamais l'API, donc aucun réglage CORS n'est nécessaire.
3. FastAPI valide les filtres, puis `services/statistics.py` interroge PostgreSQL en lecture seule.
4. Les types TypeScript sont générés depuis l'API (`npm run types`) : une réponse modifiée provoque une erreur de compilation, pas un bug à l'écran.

| Endpoint | Contenu |
|---|---|
| `GET /api/metadata` | Bornes des données, valeurs des filtres |
| `GET /api/statistics/summary` | Total, moyenne par jour, comparaison à l'année précédente |
| `GET /api/statistics/categories` | Répartition et évolution par catégorie |
| `GET /api/statistics/monthly` | Moyenne quotidienne par mois |
| `GET /api/statistics/areas` | Régions (taux) et départements (densité) |
| `GET /api/statistics/temporal` | Profils par heure, jour et mois, avec marges d'erreur, et évolution sur un an |
| `GET /api/map/departments` | Contours simplifiés, en GeoJSON |
| `GET /api/map/hexagons` | Incidents agrégés par maille de 250, 500 ou 1 000 m de côté |
| `GET /api/map/clusters` | Regroupements DBSCAN, HDBSCAN ou KDE, résumés par des ellipses |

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
│   ├── features/         # dashboard, map, filters, imports, analysis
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

Les raisons de ces choix sont dans [DECISIONS.md](DECISIONS.md), le schéma dans [DATABASE.md](DATABASE.md), les méthodes de regroupement dans [CLUSTERING.md](CLUSTERING.md), l'analyse temporelle dans [TEMPORAL.md](TEMPORAL.md).
