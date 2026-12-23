# Base de données

> État : la base locale `crime_intel` existe avec PostGIS. Les tables ci-dessous ne sont pas encore créées.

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
                              N
                              │
                              1
                         import_batch 1──N import_error
```

`department_population` est rattachée à `department` (une ligne par année).

## Tables

| Table | Colonnes principales |
|---|---|
| `region` | `id`, `code` unique, `name`, `geom MultiPolygon(4326)` |
| `department` | `id`, `region_id`, `code` unique, `name`, `geom MultiPolygon(4326)` |
| `department_population` | `department_id`, `year`, `population`, `source` ; clé primaire (`department_id`, `year`) |
| `incident_category` | `id`, `code` unique, `label` |
| `import_batch` | `id`, `filename`, `file_hash` unique, `status`, `rows_total`, `rows_accepted`, `rows_rejected`, `created_at` |
| `import_error` | `id`, `batch_id`, `row_number`, `field`, `message` |
| `incident` | `id`, `source`, `external_ref`, `category_id`, `department_id`, `import_batch_id`, `occurred_at timestamptz`, `location Point(4326)` nullable, `location_precision` |
| `analysis_run` (phase 6) | `id`, `algorithm`, `params jsonb`, `filters jsonb`, `result jsonb`, `created_at` |

## Règles

- **Doublons certains** : `UNIQUE (source, external_ref)`. Les doublons probables sont signalés, jamais supprimés automatiquement.
- **Position manquante** : `NULL`. La placer au centre du département créerait un faux regroupement.
- **`department_id` est stocké**, bien que déductible du point : les agrégations sont plus simples et l'incident reste exploitable sans position.
- **Aucune colonne** sur les victimes ou les suspects.

## Index

- GiST sur les colonnes géométriques.
- B-tree sur `occurred_at`, (`category_id`, `occurred_at`) et (`department_id`, `occurred_at`).

## Systèmes de coordonnées

- Stockage : EPSG:4326 (degrés).
- Calcul des distances : EPSG:32628 (UTM 28N, mètres).

## À vérifier

- Source, licence et date des limites administratives, dont la présence du département de Keur Massar.
- Source et année des données de population.
