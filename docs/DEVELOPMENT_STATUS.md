# État du développement

Dernière mise à jour : 2026-12-23

## Situation actuelle

Phases 0 à 2 terminées : la base contient les zones administratives, la population régionale et 12 000 incidents synthétiques.

## Phases

| Phase | Contenu | Terminé quand | État |
|---|---|---|---|
| 0. Socle | Git, venv, base PostGIS, premier test | Un test passe et PostGIS répond | Terminée |
| 1. Données | Générateur synthétique, exploration en notebook | Le jeu est reproductible et ses regroupements sont connus | Terminée |
| 2. Base | Schéma, migrations, limites administratives | 10 questions résolues en SQL pur | Terminée |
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
- Dépôt Git publié sur GitHub (branche `main`).
- Squelette du backend, venv, pytest, Ruff et mypy installés.
- Test de connexion à PostGIS.
- Générateur synthétique : 12 000 incidents sur 2024-2025, cinq regroupements, 40 % de bruit, 3 % sans position.
- Notebook d'exploration `notebooks/01_exploration.ipynb`.
- Modèles SQLAlchemy et migration Alembic `0001`.
- Chargement des 14 régions, 46 départements, populations régionales, catégories et incidents.
- Générateur branché sur les limites réelles de la région de Dakar.
- 10 requêtes SQL commentées dans `backend/sql/`.
- README.

## Commandes utiles

Depuis `backend/` :

```bash
.venv/bin/alembic upgrade head              # applique les migrations
.venv/bin/python -m crime_intel.synthetic   # génère data/raw/
.venv/bin/python -m crime_intel.db.seed     # charge la base
.venv/bin/pytest
.venv/bin/ruff check .
.venv/bin/mypy
```

## Prochaine tâche

Phase 3, import de fichiers CSV :

1. Créer les tables `import_batch` et `import_error`.
2. Valider chaque ligne et enregistrer les erreurs avec leur numéro.
3. Repérer les doublons certains et probables.
4. Tester avec un CSV volontairement sale.

## Problèmes ouverts

- Pas de population par département : les taux pour 100 000 habitants s'arrêtent à la région.
- Le bruit synthétique couvre uniformément la région de Dakar, sans tenir compte de la population.
- Licence du dépôt à choisir.
