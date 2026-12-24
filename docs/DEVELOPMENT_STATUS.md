# État du développement

Dernière mise à jour : 2026-12-23

## Situation actuelle

Phases 0 à 7 terminées : l'API, le tableau de bord, la carte, les regroupements spatiaux et l'analyse temporelle fonctionnent en local, sur ordinateur et mobile.

## Phases

| Phase | Contenu | Terminé quand | État |
|---|---|---|---|
| 0. Socle | Git, venv, base PostGIS, premier test | Un test passe et PostGIS répond | Terminée |
| 1. Données | Générateur synthétique, exploration en notebook | Le jeu est reproductible et ses regroupements sont connus | Terminée |
| 2. Base | Schéma, migrations, limites administratives | 10 questions résolues en SQL pur | Terminée |
| 3. Import | Validation, nettoyage, historique | Un CSV volontairement sale est traité correctement | Terminée |
| 4. API et tableau de bord | Endpoints, indicateurs, graphiques | Le tableau de bord affiche les vraies requêtes | Terminée |
| 5. Carte | Départements, hexagones, filtres | Les zones sont comparables en nombre et en densité | Terminée |
| 6. Machine Learning | DBSCAN, HDBSCAN, KDE | Les résultats sont comparés à la vérité connue | Terminée |
| 7. Analyse temporelle | Heures, jours, mois, tendances | Les écarts sont distingués du bruit | Terminée |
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
- Import CSV : validation, doublons, historique, simulation (migration `0002`, voir [IMPORT.md](IMPORT.md)).
- API FastAPI : 5 endpoints agrégés, effectifs de 1 à 4 masqués.
- Tableau de bord Next.js : filtres, total, évolution mensuelle, catégories, départements, comparaison annuelle.
- Carte Leaflet : départements par nombre ou par km², concentrations par hexagones, filtres partagés avec le tableau de bord.
- Regroupements DBSCAN, HDBSCAN et KDE : comparés à la vérité connue, contrôlés sur du bruit pur, affichés sur la carte (voir [CLUSTERING.md](CLUSTERING.md)).
- Page « Rythmes » : heures, jours, mois et évolution annuelle, avec marges d'erreur contrôlées sur les poids du générateur et sur du bruit (voir [TEMPORAL.md](TEMPORAL.md)).
- Correction : la carte plantait quand on y revenait par le menu.

## Commandes utiles

Depuis `backend/` :

```bash
.venv/bin/alembic upgrade head              # applique les migrations
.venv/bin/python -m crime_intel.synthetic   # génère data/raw/
.venv/bin/python -m crime_intel.services.seed   # charge la base
.venv/bin/python -m crime_intel.cli history     # historique des imports
.venv/bin/python -m crime_intel.ml              # compare les méthodes de regroupement
.venv/bin/python -m crime_intel.analytics       # contrôle les profils temporels
.venv/bin/pytest
.venv/bin/ruff check .
.venv/bin/mypy
```

Lancer l'application : voir le [README](../README.md#lancer-lapplication).

## Prochaine tâche

Phase 8, rapports et finition, en étapes séparées :

1. Rapport PDF (Jinja2, WeasyPrint) : statistiques, graphiques, carte et limites.
2. Intégration continue : tests et contrôles à chaque envoi sur GitHub.
3. Authentification, puis Docker.

## Problèmes ouverts

- Pas de population par département : les taux pour 100 000 habitants s'arrêtent à la région.
- Le bruit synthétique couvre uniformément la région de Dakar, sans tenir compte de la population.
- Licence du dépôt à choisir.
- Aucune commande ne permet encore d'annuler un import.
- L'import devra être protégé par authentification avant d'être exposé par l'API.
- Un effectif masqué peut parfois se déduire par soustraction (total moins les autres lignes, ou mailles de tailles différentes). Sans enjeu avec des données inventées, à traiter avant toute donnée réelle.
- L'API n'a pas d'authentification : elle ne doit pas être exposée sur Internet.
- Aucun test automatisé côté frontend ; pas de thème sombre.
- La page d'erreur accuse toujours l'API, même quand le problème vient de l'interface.
- Le fond de carte est chargé par le navigateur chez OpenStreetMap, qui voit donc l'adresse IP du visiteur et la zone consultée.
- Les hexagones ne tiennent pas compte de la population : ils montrent des volumes, pas un risque. Les regroupements ont la même limite.
