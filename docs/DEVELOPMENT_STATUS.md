# État du développement

Dernière mise à jour : 2026-12-23

## Situation actuelle

Phases 0 et 1 terminées : l'environnement fonctionne et un jeu de données synthétiques reproductible est disponible.

## Phases

| Phase | Contenu | Terminé quand | État |
|---|---|---|---|
| 0. Socle | Git, venv, base PostGIS, premier test | Un test passe et PostGIS répond | Terminée |
| 1. Données | Générateur synthétique, exploration en notebook | Le jeu est reproductible et ses regroupements sont connus | Terminée |
| 2. Base | Schéma, migrations, limites administratives | 10 questions résolues en SQL pur | À faire |
| 3. Import | Validation, nettoyage, historique | Un CSV volontairement sale est traité correctement | À faire |
| 4. API et tableau de bord | Endpoints, indicateurs, graphiques | Le tableau de bord affiche les vraies requêtes | À faire |
| 5. Carte | Agrégats, heatmap, filtres | Les zones sont comparables en nombre et en taux | À faire |
| 6. Machine Learning | DBSCAN, HDBSCAN, KDE | Les résultats sont comparés à la vérité connue | À faire |
| 7. Analyse temporelle | Heures, jours, mois, tendances | Les écarts sont distingués du bruit | À faire |
| 8. Rapports et finition | PDF, authentification, CI, Docker | Un rapport complet inclut ses limites | À faire |

## Terminé

- Analyse des besoins et de l'environnement local.
- Proposition d'architecture, de modèle de données et de phases.
- Création de la documentation initiale.
- PostgreSQL 18.7 et PostGIS 3.7.1 installés, base `crime_intel` créée sur le port 5433.
- Dépôt Git initialisé (branche `main`, aucun commit).
- Squelette du backend, venv, pytest, Ruff et mypy installés.
- Test de connexion à PostGIS.
- Générateur synthétique : 12 000 incidents sur 2024-2025, cinq regroupements, 40 % de bruit, 3 % sans position.
- Notebook d'exploration `notebooks/01_exploration.ipynb`.

## Commandes utiles

Depuis `backend/` :

```bash
.venv/bin/python -m crime_intel.synthetic   # génère data/raw/
.venv/bin/pytest
.venv/bin/ruff check .
.venv/bin/mypy
```

## Prochaine tâche

Phase 2 :

1. Choisir la source des limites administratives (licence, date, présence de Keur Massar).
2. Écrire les modèles SQLAlchemy et la première migration Alembic.
3. Charger les régions, les départements et les catégories.
4. Répondre à 10 questions en SQL pur.

## Problèmes ouverts

- Le contour de la zone synthétique est approximatif : à remplacer par les limites administratives.
- Sources des limites administratives et de la population à choisir (voir [DATABASE.md](DATABASE.md)).
