# Base de données

> État : schéma créé par la migration `0001`. Les tables marquées d'une phase ne sont pas encore créées.

PostgreSQL 18.7 avec PostGIS 3.7.1, sur le port 5433.

## Utilisation locale

```bash
# Démarrer (à refaire après un redémarrage du Mac)
brew services run postgresql@18

# Ouvrir la base
/opt/homebrew/opt/postgresql@18/bin/psql -p 5433 crime_intel

# Arrêter
brew services stop postgresql@18
```

## Relations

```text
region 1──N department 1──N incident N──1 incident_category
   │
   └──N region_population
```

## Tables

| Table | Colonnes principales |
|---|---|
| `region` | `id`, `code` unique, `name`, `geom MultiPolygon(4326)` |
| `region_population` | `region_id`, `year`, `population`, `source` ; clé primaire (`region_id`, `year`) |
| `department` | `id`, `region_id`, `code` unique, `name`, `geom MultiPolygon(4326)` |
| `incident_category` | `id`, `code` unique, `label` |
| `incident` | `id`, `source`, `external_ref`, `category_id`, `department_id` nullable, `occurred_at timestamptz`, `location Point(4326)` nullable, `location_precision` |
| `import_batch` (phase 3) | `id`, `filename`, `file_hash` unique, `status`, `rows_total`, `rows_accepted`, `rows_rejected`, `created_at` ; référencée par `incident.import_batch_id` |
| `import_error` (phase 3) | `id`, `batch_id`, `row_number`, `field`, `message` |
| `analysis_run` (phase 6) | `id`, `algorithm`, `params jsonb`, `filters jsonb`, `result jsonb`, `created_at` |

## Migrations

Depuis `backend/` :

```bash
.venv/bin/alembic upgrade head   # appliquer
.venv/bin/alembic check          # vérifier que les modèles et la base concordent
.venv/bin/alembic downgrade -1   # annuler la dernière (supprime les données de ses tables)
```

## Règles

- **Doublons certains** : `UNIQUE (source, external_ref)`. Les doublons probables sont signalés, jamais supprimés automatiquement.
- **Position manquante** : `NULL`. La placer au centre du département créerait un faux regroupement.
- **`department_id` est stocké**, bien que déductible du point : les agrégations sont plus simples et l'incident reste exploitable sans position.
- **Position et précision concordent** : une contrainte impose `location_precision = 'unknown'` si, et seulement si, la position est absente.
- **Aucune colonne** sur les victimes ou les suspects.

## Index

- GiST sur les colonnes géométriques.
- B-tree sur `occurred_at`, (`category_id`, `occurred_at`) et (`department_id`, `occurred_at`).

## Systèmes de coordonnées

- Stockage : EPSG:4326 (degrés).
- Calcul des distances : EPSG:32628 (UTM 28N, mètres).

## Données de référence

| Donnée | Source | Contenu |
|---|---|---|
| Limites administratives | COD-AB Sénégal (OCHA), CC BY-IGO, valides depuis le 2024-05-20 | 14 régions, 46 départements, dont Keur Massar |
| Population | COD-PS Sénégal (ANSD, OCHA), CC BY-IGO | Projections 2022, par région uniquement |

Les codes diffèrent entre les deux fichiers (`SEN.001` et `SN01`). Le rapprochement passe par la colonne `adm1_srcid` des limites.
